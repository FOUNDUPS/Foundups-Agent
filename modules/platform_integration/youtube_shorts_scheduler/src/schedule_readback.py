"""Read an existing schedule from its own clean Studio details editor."""
from datetime import datetime

import pytz
from selenium.webdriver.support.ui import WebDriverWait

from modules.infrastructure.foundups_selenium.src.youtube_verification import VerificationHandoff
from .peak_window import PEAK_SLOTS_TZ
from .schedule_inventory import _SHADOW_QUERY_SCRIPT, _STUDIO_MENU_STATE_SCRIPT
from .video_policy import DETAIL_ACTION_SCRIPT, DETAIL_SNAPSHOT_SCRIPT, detail_identity, read_policy, save_digest


_OPEN_CONTROL = """
const visible = el => el.isConnected && el.getClientRects().length;
const labels = Array.from(document.querySelectorAll('#visibility-status-span, #visibility-text'))
  .filter(visible).map(el => (el.innerText || '').trim().toLowerCase()).filter(Boolean);
const buttons = Array.from(document.querySelectorAll(
  "ytcp-video-metadata-visibility :is(button,ytcp-icon-button#select-button)[aria-label='Edit video visibility status']"))
  .filter(el => visible(el) && !el.disabled && !el.hasAttribute('disabled') && el.getAttribute('aria-disabled') !== 'true');
return labels.length && labels.every(text => text === 'scheduled') && buttons.length === 1 ? buttons[0] : null;
"""

_DIALOG = DETAIL_ACTION_SCRIPT + _SHADOW_QUERY_SCRIPT + _STUDIO_MENU_STATE_SCRIPT + """
const native = window.ytcfg?.get?.('CHANNEL_ID') || window.yt?.config_?.CHANNEL_ID;
const dialogs = Array.from(document.querySelectorAll('tp-yt-paper-dialog, [role="dialog"]')).filter(visible);
const pickers = Array.from(document.querySelectorAll('ytcp-visibility-scheduler')).filter(visible);
if (pickers.length !== 1) return null;
const dialog = pickers[0].closest('tp-yt-paper-dialog, [role="dialog"]');
if (!dialog || !dialogs.includes(dialog) || dialogs.some(el => !el.contains(dialog))) return null;
const cancel = Array.from(dialog.querySelectorAll('button')).filter(el => visible(el) && !el.disabled
  && el.getAttribute('aria-disabled') !== 'true' && (el.innerText || '').trim() === 'Cancel');
if (cancel.length) return cancel.length === 1 ? [dialog, cancel[0]] : null;
const done = [...dialog.querySelectorAll('ytcp-button#save-button')].filter(visible);
if (done.length !== 1 || !studioVisibilityDone(done[0]) || !dialog.contains(document.activeElement) ||
    !studioDetailDisabled(studioDetailAction('Undo changes')) ||
    [...document.querySelectorAll('[role="alertdialog"]')].some(visible) || studioOpenMenus(native).length) return null;
return [dialog, null];
"""


def _editor(owner, session, *, prompt):
    if not session.window_handle or owner.driver.current_window_handle != session.window_handle:
        raise ValueError('editor_window_changed')
    snapshot = owner.driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
    detail_identity(snapshot, session.channel_id, session.video_id)
    if (snapshot.get('save_disabled') is not True or snapshot.get('prompt_open') is not prompt
            or any(snapshot.get(k) != v for k, v in session.staged.items())):
        raise ValueError('editor_changed')
    return snapshot


def read_clean_schedule(owner, session, expected):
    """Open only a positive Scheduled detail, inspect its stored fields and cancel the inspection."""
    try:
        _editor(owner, session, prompt=False)
        if expected.get('visibility') != 'scheduled' or not expected.get('timezone'):
            return None
        control = owner.driver.execute_script(_OPEN_CONTROL)
        if not control:
            return None
        _editor(owner, session, prompt=False)
        control.click()
        dialog, _ = WebDriverWait(owner.driver, 4).until(lambda d: d.execute_script(_DIALOG))
        observed = None
        try:
            _editor(owner, session, prompt=True)
            zone = owner.verify_schedule_timezone(expected['timezone'])
            observed = owner.verify_schedule_picker(expected)
        except VerificationHandoff:
            raise
        except Exception:
            pass
        # A changed tab, second popup, dirty draft or different dialog belongs to its owner.
        _editor(owner, session, prompt=True)
        current = owner.driver.execute_script(_DIALOG)
        if not current or current[0] != dialog:
            return None
        if current[1] is None:
            # The native popup has only Done. Dismiss our focused, unchanged
            # inspection just as the editor does, without staging another write.
            from selenium.webdriver.common.action_chains import ActionChains
            from selenium.webdriver.common.keys import Keys
            ActionChains(owner.driver).send_keys(Keys.ESCAPE).perform()
        else:
            current[1].click()
        WebDriverWait(owner.driver, 4).until(lambda d: d.execute_script(_DIALOG) is None)
        after = _editor(owner, session, prompt=False)
        if not observed or after.get('audience_ready') is not True or type(after.get('made_for_kids')) is not bool:
            return None
        return {**observed, 'timezone': zone, 'made_for_kids': after['made_for_kids']}
    except VerificationHandoff:
        raise
    except Exception:
        return None


def confirm_reopened_schedule(owner, session):
    """Settle the durable Save claim only against a separately observed equal digest."""
    from modules.communication.livechat.src.operator_command_queue import verify_video_policy_save
    from modules.communication.livechat.src.video_policy import ReopenedScheduleReadback
    observed = owner.read_clean_schedule(session, session.requested_schedule)
    if observed != session.requested_schedule:
        return None
    after = _editor(owner, session, prompt=False)
    fields = {k: after[k] for k in session.staged}
    fingerprints = {}
    for surface in ('metadata', 'scheduling'):
        current = read_policy(session.channel_id, session.video_id, surface=surface)
        if current['fingerprint'] != session.policies[surface]['fingerprint']:
            return None
        fingerprints[surface + '_fingerprint'] = current['fingerprint']
    instant = pytz.timezone(observed['timezone']).localize(
        datetime.strptime(f"{observed['date']} {observed['time']}", '%b %d, %Y %I:%M %p'), is_dst=None)
    result = verify_video_policy_save(session.channel_id, session.video_id, draft_sha256=session.draft_sha256,
        readback_sha256=save_digest(session.channel_id, session.video_id, fields, observed),
        schedule_readback=ReopenedScheduleReadback(after['channel_id'], after['url'], fields, observed),
        **fingerprints)
    if not isinstance(result, dict) or result.get('verified') is not True:
        return None
    return {**observed, 'channel_id': session.channel_id, 'video_id': session.video_id, 'independent': True,
            'schedule_et': instant.astimezone(pytz.timezone(PEAK_SLOTS_TZ)).isoformat()}

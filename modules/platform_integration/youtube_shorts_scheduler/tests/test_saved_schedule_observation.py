"""Offline end-to-end calendar allocation, durable claims and saved-slot readback."""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from modules.platform_integration.youtube_shorts_scheduler.src import schedule_readback
from modules.platform_integration.youtube_shorts_scheduler.tests.test_calendar_reservations import (
    CHANNEL, FIRST, SECOND,
)
from modules.platform_integration.youtube_shorts_scheduler.tests.test_video_policy_save_readback import (
    owned_editor, schedule_with_fake_picker,
)


@pytest.mark.parametrize('problem', [None, 'wrong_time', 'wrong_zone', 'unchecked', 'wrong_video', 'no_label'])
def test_real_save_owner_reopens_and_reads_independent_fields(owned_editor, monkeypatch, problem):
    dom, state, calls, queue = owned_editor
    dom._policy_calendar_required = dom._policy_confirm_schedule = True
    dom._policy_before_schedule_submit = lambda session: None
    opened = SimpleNamespace(click=lambda: state.update(prompt_open=True))
    cancel = SimpleNamespace(click=lambda: state.update(prompt_open=False))
    dialog = object()
    def snapshot(script, *_):
        reloaded = bool(calls['refreshes'])
        if script == schedule_readback._OPEN_CONTROL:
            return None if problem == 'no_label' else opened
        if script == schedule_readback._DIALOG:
            return [dialog, cancel] if state['prompt_open'] else None
        if 'return controls.map' in script:
            return ['New York' if reloaded and problem == 'wrong_zone' else 'Tokyo']
        if 'radios.length' in script:
            return dict(selected=not (reloaded and problem == 'unchecked'), date='Nov 2, 2099',
                        time='12:00 PM' if reloaded and problem == 'wrong_time' else '1:00 PM', invalid=False)
        result = deepcopy(state)
        if reloaded and problem == 'wrong_video':
            result['url'] = result['url'].replace(FIRST, SECOND)
        return result
    dom.driver.execute_script = snapshot
    assert schedule_with_fake_picker(dom) is (problem is None)
    assert calls == {'clicks': 1, 'refreshes': 1}
    claim = queue._read_json(queue.state_path, {})['video_effect_claims'][-1]
    if problem is None:
        receipt = dom._policy_edit().verified_schedule
        assert receipt['schedule_et'] == '2099-11-01T23:00:00-05:00'
        assert receipt['video_id'] == FIRST and receipt['channel_id'] == CHANNEL
        assert receipt['independent'] and receipt['visibility'] == 'scheduled'
        assert claim['outcome'] == 'applied'
    else:
        assert dom._policy_edit().verified_schedule is None and claim['outcome'] == 'unknown'
    assert state['prompt_open'] is False


def test_expanded_schedule_without_radio():
    import ast
    import inspect
    import json
    import subprocess
    import textwrap
    from modules.platform_integration.youtube_shorts_scheduler.src.dom_automation import YouTubeStudioDOM

    tree = ast.parse(textwrap.dedent(inspect.getsource(YouTubeStudioDOM.verify_schedule_picker)))
    script, = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and
               isinstance(n.value, str) and "const pickers" in n.value]
    check = r"""
    const read=new Function("document",JSON.parse(require("fs").readFileSync(0,"utf8")));
    const shown={offsetWidth:30}, hidden={getClientRects:()=>[]};
    for(const scenario of ["expanded","hiddenRadio","notSchedule","both","error","unchecked","radio"]){
        const scope={querySelector(q){
            if(q.includes("PUBLISH_FROM_PRIVATE"))return scenario==="hiddenRadio"?hidden:null;
            return q.includes("first-container") || scenario==="both" ? shown : hidden;
        },querySelectorAll(q){return q.startsWith("tp-")&&["radio","unchecked"].includes(scenario)
          ? [{...shown,checked:scenario==="radio",getAttribute:()=>null}]:[];},
          getAttribute:()=>scenario==="error"?"error":"active"};
        const picker={...shown,closest:()=>scope,matches:q=>scenario!=="notSchedule"&&q.includes("#second-container"),
          querySelectorAll:q=>q.includes("datepicker")?[{...shown,innerText:"Dec 25, 2099"}]:[{...shown,value:"2:00 PM"}]};
        const result=read({querySelectorAll:()=>[picker]});
        if(!!(result?.selected&&!result.invalid)!==["expanded","radio"].includes(scenario))throw Error(scenario);
    }
    """
    subprocess.run(["node", "-e", check], input=json.dumps(script), text=True, check=True)


@pytest.mark.parametrize("problem", [None, "changed", "search", "filter", "channel", "loading", "missing", "upload"])
def test_empty_inventory_needs_two_bound_frames(problem, monkeypatch):
    from modules.platform_integration.youtube_shorts_scheduler.src.schedule_inventory import verified_empty_unlisted
    monkeypatch.setattr("time.sleep", lambda _: None)
    page = dict(channel_id=CHANNEL, url=f"https://studio.youtube.com/channel/{CHANNEL}/videos/short",
                chip_texts=["Visibility: Unlisted"], search_text="", loading=False, rows=[],
                native_filtered_empty=True, empty=True, previous_page=None, next_page=None)
    page.update({"search": dict(search_text="x"), "filter": dict(chip_texts=["Private"]),
                 "channel": dict(channel_id="foreign"), "loading": dict(loading=True),
                 "missing": dict(native_filtered_empty=False),
                 "upload": dict(url=page["url"].replace("/short", "/upload"))}.get(problem, {}))
    frames = iter([page, dict(page, loading=True) if problem == "changed" else page])
    dom = SimpleNamespace(driver=SimpleNamespace(current_window_handle="same-tab", execute_script=lambda _: next(frames)))
    assert verified_empty_unlisted(dom, CHANNEL) is (problem is None)


@pytest.mark.parametrize("case", [
    "blank", "missing_button", "set", "conflict", "unknown", "changed", "blocked", "popup",
    "wrong_tab", "submitted", "no_policy", "unchanged", "notice", "disabled_again",
    "switched_tab", "switched_late", "new_popup", "changed_policy", "changed_policy_late",
])
def test_disabled_save_inspects_only_the_bound_audience(owned_editor, monkeypatch, case):
    from types import SimpleNamespace
    from modules.platform_integration.youtube_shorts_scheduler.src import video_policy as policy
    from modules.platform_integration.youtube_shorts_scheduler.src import dom_automation
    dom, state, calls, queue = owned_editor
    state.update(made_for_kids=False if case == "set" else None, save_disabled=True,
                 save_present=case != "missing_button", prompt_open=case == "popup", audience_ready=True,
                 earnings_notice="no_ad_earnings" if case == "notice" else None)
    session = dom.begin_policy_edit()
    if case != "unchanged":
        dom.edit_title("A verified video title")
    control = dom.wait_for_clickable()
    control.is_displayed = control.is_enabled = lambda: True
    def visibility():
        if case == "switched_tab":
            dom.driver.current_window_handle = "another-editor-of-same-video"
        return "private" if case == "blocked" else "unlisted"
    dom.read_edit_page_visibility = visibility
    dom._native_header_save = lambda: (None if case == "missing_button" and state["save_disabled"]
        else {"header_save": None if state["save_disabled"] else control})
    observed, selected = [], []
    def vision(driver, channel, video, handle, *, audience):
        assert (channel, video, handle) == (session.channel_id, session.video_id, session.window_handle) and audience
        observed.append(True)
        if case == "changed":
            state["description"] = "operator intervened"
        return {"set": "not_for_kids", "unknown": "unknown", "conflict": "made_for_kids"}.get(case, "blank")
    monkeypatch.setattr(policy, "observe_stalled_editor", vision)
    def choose(button):
        selected.append(button)
        state.update(made_for_kids=False, save_present=True, save_disabled=case == "disabled_again")
    radio = SimpleNamespace(is_displayed=lambda: True, is_enabled=lambda: True, click=lambda: choose(radio))
    def lookup(_, selector):
        if "VIDEO_MADE_FOR_KIDS" not in selector:
            return []
        if case == "switched_late":
            dom.driver.current_window_handle = "another-editor-of-same-video"
        if case == "new_popup":
            state["prompt_open"] = True
        if case == "changed_policy_late":
            monkeypatch.setattr(policy, "audience_target", lambda _: True)
        return [radio]
    dom.driver.find_elements = lookup
    if case == "changed_policy":
        resolved = iter((False, True))
        monkeypatch.setattr(policy, "audience_target", lambda _: next(resolved, True))
    if case == "disabled_again":
        def wait(_driver, _timeout):
            def until(check):
                assert check(_driver) is False
                raise dom_automation.TimeoutException()
            return SimpleNamespace(until=until)
        monkeypatch.setattr(dom_automation, "WebDriverWait", wait)
    if case == "wrong_tab":
        dom.driver.current_window_handle = "other"
    if case == "submitted":
        session.submitting = True
    if case == "no_policy":
        def unknown(_):
            raise policy.PreSaveAuditBlocked("audience_policy_unconfigured")
        monkeypatch.setattr(policy, "audience_target", unknown)
    if case in {"blank", "missing_button"}:
        assert dom.click_save() is True
        assert observed == [True] and selected == [radio] and state["made_for_kids"] is False
        assert calls == {"clicks": 1, "refreshes": 1}
        assert len(queue._read_json(queue.state_path, {})["video_effect_claims"]) == 1
    else:
        with pytest.raises(policy.VideoPolicyBlocked):
            dom.click_save()
        assert not queue._read_json(queue.state_path, {}).get("video_effect_claims")
        assert calls == {"clicks": 0, "refreshes": 0}
        assert len(selected) == int(case == "disabled_again")
        assert len(observed) == int(case not in {"wrong_tab", "submitted", "popup", "notice"})

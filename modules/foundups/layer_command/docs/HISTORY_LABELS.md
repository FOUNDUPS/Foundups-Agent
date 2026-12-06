# Last-seen caption placement correction

2026-11-06 JST. Local correction to the explicit last-seen lab only.
[Receipt](HISTORY_LABELS_RECEIPT_20261106.json). The previous public screenshot
showed age/expiry text overlapping district captions and visible unit glyphs.
This slice corrects placement; it does not change detection or contact history.

historyLabelLayout(admitted_own_view, phase, ttl) reuses contactHistory and the
existing pixel coordinate owner. It returns each saved anchor, caption box,
label lines and compact/crowded flags. Only current public district geometry,
current own/detected unit geometry and saved prior sightings are read. Own-unit
motion allowance is reserved without reading a future frame. Anchors, age,
expiry and identity remain unchanged.

The deterministic search tries eight positions at each of three distances,
avoiding district captions, current unit/motion bounds, marker boxes and already
placed labels. Primary captions stay inside the board. Dense cases can use
small single-line captions in the canvas margins. A last-resort margin slot is
explicitly flagged crowded if it cannot avoid every obstacle; this is not a
universal layout guarantee for arbitrary imported geometry. Normal qualified
R2 recordings and the48-contact dense fixture need no crowded placement.

Thin dashed leaders connect relocated captions to hollow markers. They grant
no current-unit, sensing, occupation or order authority. The existing normal
route remains unchanged, and the offline/default-promotion gate stays OPEN.

## Evidence

Six selected Node cases pass: three new placement tests and three relevant
render/cache regressions. A separate rectangle/window oracle checks292 saved
public layouts,56 labels and20 unchanged default-render traces. Known-geometry
label collisions:0. The dense fixture checks48 simultaneously stale contacts,
canvas bounds and non-overlapping caption boxes. Prefix guards, immutability,
referee refusal and exact expiry are preserved. This is same-author verification,
not independent reviewer approval or RSI transfer.

The already running HTTP preview showed clearer separated age/expiry captions
at phase25 at1280px and390px widths, and no markers at their phase27 expiry.
No server restart, new model/game-policy comparison, private input execution,
payment, publication or deployment occurred. Python owners and all60 protected
history/budget/staging bindings are unchanged. Both earlier receipts remain
immutable. Existing disconnected-browser qualification remains unverified.

During restoration, a perspective selected before initial recording readiness
was overwritten by the initial Blue view; selecting it after readiness worked.
That is a separate measured startup-control issue, not repaired in this slice.
Next add a bounded startup-readiness guard with delayed-load/error tests rather
than repeating completed query/layout qualification. Preserve the optional
offline gate independently; no inference route or referee change is needed.

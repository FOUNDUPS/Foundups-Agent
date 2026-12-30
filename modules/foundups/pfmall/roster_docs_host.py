"""Owner-scoped Docs connector adapter. No scheduler registration or file creation."""
import json
from hashlib import sha256

from .kitchen_roster_sync import (_binding, _edition, _reservation, pointer_request,
                                  publish_version, roster_version)


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Ambiguous order")
    return obj


class DocsRosterHost:
    """Bound by a trusted host to one owner, order, writer and finite artifact set."""

    def __init__(self, connector, capture, owner, root, order, writer, artifacts, pins):
        for token in (root, order, writer, *artifacts):
            _binding(token)
        if not owner or root in artifacts:
            raise ValueError("Invalid owner or artifact scope")
        self.api, self.capture, self.owner = connector, capture, owner
        self.root, self.order, self.writer = root, order, writer
        self.pins = json.loads(json.dumps(pins))
        self.artifacts = frozenset(artifacts)

    def _acl(self, key):
        meta = self.api.get_file_metadata(
            fileId=key, fields="id,mimeType,shared,driveId,permissions(type,role,emailAddress)")
        permissions = meta["permissions"]
        if (meta["id"] != key or meta["shared"] is not False or meta["drive_id"]
                or meta["mime_type"] != "application/vnd.google-apps.document"
                or len(permissions) != 1 or permissions[0]["type"] != "user"
                or permissions[0]["role"] != "owner"
                or permissions[0]["emailAddress"] != self.owner):
            raise ValueError("Document ownership drift")

    def _read(self, key):
        self._acl(key)
        doc = self.api.get_document(document_id=key)
        self._acl(key)
        if doc["documentId"] != key:
            raise ValueError("Wrong document")
        _binding(doc["revisionId"])
        return doc

    def private_snapshot(self, key):
        if key not in self.artifacts:
            raise ValueError("Unregistered edition")
        doc = self._read(key)
        tab, = doc["tabs"]
        if tab.get("childTabs"):
            raise ValueError("Unexpected nested tabs")
        lines = []
        for c in tab["body"]["content"]:
            if "sectionBreak" not in c:
                lines.extend(e["textRun"]["content"] for e in c["paragraph"]["elements"])
        return True, doc["revisionId"], "".join(lines).removesuffix("\n").encode()

    def _order(self, key):
        if key != self.root:
            raise ValueError("Wrong root")
        doc = self._read(key)
        matches = []
        for tab in doc["tabs"]:
            if tab.get("childTabs"):
                raise ValueError("Unsupported nested order scope")
            for c in tab["body"]["content"]:
                line = "".join(e.get("textRun", {}).get("content", "")
                               for e in c.get("paragraph", {}).get("elements", []))
                if not line.startswith("- {") or self.order not in line:
                    continue
                row = json.loads(line[2:], object_pairs_hook=_unique)
                if row.get("id") == self.order:
                    matches.append((tab["tabId"], c["startIndex"], line, row))
        if len(matches) != 1:
            raise ValueError("Missing or ambiguous order")
        tab, start, line, row = matches[0]
        claim = row["sync_versions_1230"]
        marker = row.get("roster_publication")
        if not marker:
            raise ValueError("No reserved publication marker")
        if (claim["state"] != "CLAIMED" or claim["claimant"] != self.writer
                or claim.get("generation") != marker["generation"]):
            raise ValueError("Inactive writer")
        old = marker["snapshot"]
        if old is not None:
            if type(old) is not list:
                raise ValueError("Wrong snapshot encoding")
            old = tuple(old)
        lease = (key, doc["revisionId"], marker["generation"], old)
        _reservation(lease)
        if old:
            self.verify(old)
        return lease, tab, start, line

    def verify(self, edition):
        _edition(self.root, edition)
        _, revision, body = self.private_snapshot(edition[0])
        if revision != edition[1] or sha256(body).hexdigest() != edition[2]:
            raise ValueError("Edition changed")
        return body

    def private_pointer(self, key):
        return self._order(key)[0]

    def replace_pointer(self, doc, revision, generation, previous, winner):
        lease, tab, start, line = self._order(doc)
        if lease != (doc, revision, generation, previous):
            raise ValueError("Reservation changed")
        if self.verify(winner) != roster_version(self.pins, *self.capture()):
            raise ValueError("Source drift")
        request = pointer_request(lease, winner, tab, start, line)
        self.api.batch_update_document(**request)

    def refresh(self, lease, pins, staged, *, dry_run=True):
        _reservation(lease)
        if pins != self.pins:
            raise ValueError("Unapproved capture")
        if self.private_pointer(self.root) != lease:
            raise ValueError("Reservation changed")
        body = roster_version(pins, *self.capture())
        if lease[3] and self.verify(lease[3]) == body:
            return "unchanged"
        if type(staged) is not tuple or len(staged) != 2:
            raise ValueError("Unbound edition")
        winner = (*staged, sha256(body).hexdigest())
        self.verify(winner)
        if dry_run is not False:
            state, tab, start, line = self._order(self.root)
            if state != lease:
                raise ValueError("Reservation changed")
            pointer_request(state, winner, tab, start, line)
            return "dry-run"
        return publish_version(self, lease, pins, staged)

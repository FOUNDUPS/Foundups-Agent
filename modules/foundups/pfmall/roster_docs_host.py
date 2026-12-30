"""Owner-scoped Docs connector adapter. No scheduler registration or file creation."""
import json
from hashlib import sha256

from .kitchen_roster_sync import (END, START, _binding, _edition, _reservation, pointer_request,
                                  publish_version, roster_version)


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Ambiguous order")
    return obj


class DocsRosterHost:
    """Bound by a trusted host to one owner, order, writer and finite artifact set."""

    def __init__(self, connector, capture, owner, root, order, writer, artifacts, pins, *, canonical_tab):
        for token in (root, order, writer, *artifacts):
            _binding(token)
        if not owner or root in artifacts:
            raise ValueError("Invalid owner or artifact scope")
        _binding(canonical_tab)
        self.canonical_tab = canonical_tab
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
        boundaries = []
        if sum(t["tabId"] == self.canonical_tab for t in doc["tabs"]) != 1:
            raise ValueError("Missing or ambiguous canonical tab")
        for tab in doc["tabs"]:
            if tab.get("childTabs"):
                raise ValueError("Unsupported nested order scope")
            for c in tab["body"]["content"]:
                line = "".join(e.get("textRun", {}).get("content", "")
                               for e in c.get("paragraph", {}).get("elements", []))
                line = line.removesuffix("\n")
                if line.strip().startswith("=== ACTIVE 0102 TICKET QUEUE"):
                    if tab["tabId"] != self.canonical_tab or line not in (START, END):
                        raise ValueError("Invalid queue boundary")
                    boundaries.append(line)
                    continue
                if not line.strip().startswith("- {"):
                    continue
                row = json.loads(line.strip()[2:], object_pairs_hook=_unique)
                if row.get("id") != self.order:
                    continue
                if (tab["tabId"] != self.canonical_tab or boundaries != [START]
                        or not line.startswith("- {") or "\n" in line):
                    raise ValueError("Order outside active queue")
                matches.append((tab["tabId"], c["startIndex"], line, row))
        if boundaries != [START, END] or len(matches) != 1:
            raise ValueError("Missing or ambiguous active order")
        tab, start, line, row = matches[0]
        claim = row.get("sync_versions_1230")
        if not isinstance(claim, dict) or row.get("status") not in ("OPEN", "CLAIMED"):
            raise ValueError("Inactive order")
        marker = row.get("roster_publication")
        if not isinstance(marker, dict) or set(marker) != {"generation", "snapshot"}:
            raise ValueError("No reserved publication marker")
        if (claim.get("state") != "CLAIMED" or claim.get("claimant") != self.writer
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
        if edition[0] in {pin["id"] for pin in self.pins.values()}:
            raise ValueError("Snapshot must be separate")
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
        if type(staged) is not tuple or len(staged) != 2:
            raise ValueError("Unbound edition")
        _binding(staged[0])
        _binding(staged[1])
        if staged[0] in {pin["id"] for pin in self.pins.values()}:
            raise ValueError("Snapshot must be separate")
        body = roster_version(pins, *self.capture())
        winner = (*staged, sha256(body).hexdigest())
        self.verify(winner)
        if lease[3] == winner:
            return "unchanged"
        if dry_run is not False:
            state, tab, start, line = self._order(self.root)
            if state != lease:
                raise ValueError("Reservation changed")
            pointer_request(state, winner, tab, start, line)
            return "dry-run"
        return publish_version(self, lease, pins, staged)

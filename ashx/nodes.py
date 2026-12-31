# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Everything the program shows is a tree of nodes, like folders and files in Windows Explorer.

A folder node has children (made only when it is opened); every node has a title (its line in the
list) and a detail text (shown in the details box and in the reading window). A node can also point
to another place (bookmarks, search results): opening it goes there.
"""

import threading


class Node:
    """title, detail: text or a function returning text. children: list or function returning a list
    (None for a node without children). target: a path to go to when the node is opened.
    url: its page on ashtadhyayi.com. kind: a short word used by the bookmarks and the search.
    fields: a function returning [(label, value)], the parts of the text; the detail is made from them when none is given,
    and an export takes the chosen ones."""

    def __init__(self, key, title, detail=None, children=None, target=None, url=None, kind="", fields=None):
        self.key = str(key)
        self._title = title
        self._detail = detail
        self._children = children
        self._cache = None
        self._lock = threading.Lock()
        self.target = target
        self.url = url
        self.kind = kind
        self.fields = fields
        self.parent = None

    # ----- what the node shows -----

    @property
    def title(self):
        value = self._title() if callable(self._title) else self._title
        return value or ""

    def detail(self):
        if self._detail is None and self.fields is not None:
            from .sections import detailOf          # here, not at the top: sections reads this module
            return detailOf(self.fields()) or self.title
        value = self._detail() if callable(self._detail) else self._detail
        return value if value else self.title

    @property
    def isFolder(self):
        return self._children is not None

    def children(self):
        """The child nodes (made once, then kept)."""
        if self._children is None:
            return []
        with self._lock:
            if self._cache is None:
                made = self._children() if callable(self._children) else self._children
                made = [child for child in (made or []) if child is not None]
                for child in made:
                    child.parent = self
                self._cache = made
            return self._cache

    def isLoaded(self):
        return self._cache is not None or not callable(self._children)

    def reset(self):
        """Make the children again the next time (after a data update)."""
        with self._lock:
            self._cache = None

    def child(self, key):
        key = str(key)
        return next((c for c in self.children() if c.key == key), None)

    # ----- where the node is -----

    @property
    def path(self):
        keys = []
        node = self
        while node is not None and node.parent is not None:
            keys.append(node.key)
            node = node.parent
        return "/".join(reversed(keys))

    def ancestors(self):
        """From the top of the tree down to this node's parent."""
        result = []
        node = self.parent
        while node is not None:
            result.append(node)
            node = node.parent
        return list(reversed(result))

    def root(self):
        node = self
        while node.parent is not None:
            node = node.parent
        return node


def folder(key, title, children, detail=None, url=None, kind="", fields=None):
    return Node(key, title, detail=detail, children=children, url=url, kind=kind, fields=fields)


def leaf(key, title, detail=None, url=None, kind="", fields=None):
    return Node(key, title, detail=detail, url=url, kind=kind, fields=fields)


def resolve(root, path):
    """The node at path ("sutraani/1/1/1"), or the deepest node that exists on the way."""
    node = root
    if not path:
        return node, True
    for key in str(path).strip("/").split("/"):
        nxt = node.child(key)
        if nxt is None:
            return node, False
        node = nxt
    return node, True

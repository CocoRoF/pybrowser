"""
parser/ — HTML parsing and DOM abstraction.

Lightpanda equivalent: src/html5ever/ (Rust html5ever via C-ABI FFI)

Lightpanda approach:
  - html5ever (Rust) as streaming parser
  - 14 C-ABI callbacks to build DOM
  - Custom Slab allocator for nodes
  - Lazy initialization (29 LookupTables)

pybrowser approach:
  - lxml for fast C-based parsing (libxml2)
  - html5lib for spec-compliant parsing
  - Python classes for DOM abstraction
  - Content extractors (markdownify, trafilatura, extruct)
"""
from pybrowser.parser.html import HTMLDocument

__all__ = ["HTMLDocument"]

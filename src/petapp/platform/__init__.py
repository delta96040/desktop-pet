"""Everything that differs between Mac and Windows. Nothing else may import pyobjc or Win32."""
import sys

if sys.platform == "darwin":
    from petapp.platform import macos as system
else:
    from petapp.platform import windows as system

__all__ = ["system"]

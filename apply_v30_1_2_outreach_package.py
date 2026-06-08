# apply_v30_1_2_outreach_package.py
# CONN-CURE v30.1.2 - Expert Outreach Package
# Ejecutar desde la raiz del repo:
#   python apply_v30_1_2_outreach_package.py

from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path
from datetime import datetime

ROOT = Path.cwd()
FILES = json.loads(base64.b64decode('eyJ2MzBfcmVzZWFyY2gvb3V0cmVhY2hfcGFja2FnZS9fX2luaXRfXy5weSI6ICJcIlwiXCJWMzAuMS4yIG91dHJlYWNoIHBhY2thZ2UgYnVpbGRlci5cblxuQnVpbGRzIGEgcmV2aWV3LXJlYWR5IG5vbi1jb25maWRlbnRpYWwgcGFja2FnZSBmcm9tIHYzMC4xLjEgb3V0cHV0cy5cbkRvZXMgbm90IHNlbmQgZW1haWxzIGFuZCBkb2VzIG5vdCBwdWJsaXNoIGFueXRoaW5nLlxuXCJcIlwiXG4iLCAidjMwX3Jlc2VhcmNoL291dHJlYWNoX3BhY2thZ2UvYnVpbGRlci5weSI6ICJmcm9tIF9fZnV0dXJlX18gaW1wb3J0IGFubm90YXRpb25zXG5cbmltcG9ydCBqc29uXG5pbXBvcnQgc2h1dGlsXG5pbXBvcnQgemlwZmlsZVxuZnJvbSBkYXRldGltZSBpbXBvcnQgZGF0ZXRpbWVcbmZyb20gcGF0aGxpYiBpbXBvcnQgUGF0aFxuXG5QUk9KRUNUX1JPT1QgPSBQYXRoKF9fZmlsZV9fKS5yZXNvbHZlKCkucGFyZW50c1syXVxuRE9DUyA9IFBST0pFQ1RfUk9PVCAvIFwiZG9jc1wiXG5SRVNVTFRTID0gUFJPSkVDVF9ST09UIC8gXCJ2MzBfcmVzZWFyY2hcIiAvIFwicmVzdWx0c1wiXG5QQUNLQUdFX0RJUiA9IFBST0pFQ1RfUk9PVCAvIFwidjMwX3Jlc2VhcmNoXCIgLyBcIm91dHJlYWNoX3BhY2thZ2VcIiAvIFwiQ09OTl9DVVJFX1YzMF8xXzJfRVhQRVJUX1JFVklFV19QQUNLQUdFXCJcblpJUF9QQVRIID0gUFJPSkVDVF9ST09UIC8gXCJ2MzBfcmVzZWFyY2hcIiAvIFwib3V0cmVhY2hfcGFja2FnZVwiIC8gXCJDT05OX0NVUkVfVjMwXzFfMl9FWFBFUlRfUkVWSUVXX1BBQ0tBR0UuemlwXCJcblxuRklMRVNfVE9fSU5DTFVERSA9IFtcbiAgICAoXCJkb2NzL1YzMF8xXzFfTk9OX0NPTkZJREVOVElBTF9FWFBFUlRfQlJJRUZfRU4ubWRcIiwgXCIwMV9CUklFRl9OT05fQ09ORklERU5USUFMX0VOLm1kXCIpLFxuICAgIChcImRvY3MvVjMwXzFfMV9OT05fQ09ORklERU5USUFMX0VYUEVSVF9CUklFRl9FUy5tZFwiLCBcIjAyX0JSSUVGX05PX0NPTkZJREVOQ0lBTF9FUy5tZFwiKSxcbiAgICAoXCJkb2NzL1YzMF8xXzFfRU1BSUxfVEVNUExBVEVfRU4ubWRcIiwgXCIwM19FTUFJTF9URU1QTEFURV9FTi5tZFwiKSxcbiAgICAoXCJkb2NzL1YzMF8xXzFfRU1BSUxfVEVNUExBVEVfRVMubWRcIiwgXCIwNF9FTUFJTF9URU1QTEFURV9FUy5tZFwiKSxcbiAgICAoXCJkb2NzL1YzMF9FWFBFUlRfUkVWSUVXX1BBQ0tFVC5tZFwiLCBcIjA1X0lOVEVSTkFMX0VYUEVSVF9SRVZJRVdfUEFDS0VUX0ZVTEwubWRcIiksXG4gICAgKFwiZG9jcy9WMzBfMV9BR0VOVF9FWEVDVVRPUlMubWRcIiwgXCIwNl9BR0VOVF9FWEVDVVRPUlNfUkVBRE1FLm1kXCIpLFxuICAgIChcImRvY3MvVjMwX1NBRkVUWV9CT1VOREFSSUVTLm1kXCIsIFwiMDdfU0FGRVRZX0JPVU5EQVJJRVMubWRcIiksXG5dXG5cblJFQURNRSA9IFwiXCJcIiMgQ09OTi1DVVJFIHYzMC4xLjIgLSBFeHBlcnQgUmV2aWV3IE91dHJlYWNoIFBhY2thZ2VcblxuVGhpcyBwYWNrYWdlIGlzIG5vbi1jb25maWRlbnRpYWwgYW5kIHJldmlldy1vbmx5LlxuXG4jIyBQdXJwb3NlXG5cblRvIHJlcXVlc3QgZXhwZXJ0IGZhbHNpZmljYXRpb24vZ3VpZGFuY2Ugb24gYSBzbWFsbCBzZXQgb2YgQU1CRVIgY29tcHV0YXRpb25hbCBoeXBvdGhlc2VzIHJlbGF0ZWQgdG8gcHJpbWFyeSBhbGRvc3Rlcm9uaXNtIC8gYWxkb3N0ZXJvbmUtcHJvZHVjaW5nIGFkZW5vbWEgKEFQQSkuXG5cbiMjIFdoYXQgdGhpcyBwYWNrYWdlIGlzIE5PVFxuXG4tIE5vdCBhIGNsaW5pY2FsIHJlY29tbWVuZGF0aW9uLlxuLSBOb3QgYSB0cmVhdG1lbnQgcHJvcG9zYWwuXG4tIE5vdCBhIGxhYi1yZWFkeSBvciBzeW50aGVzaXMtcmVhZHkgY2FuZGlkYXRlIGxpc3QuXG4tIE5vdCBldmlkZW5jZSBvZiBzYWZldHkgb3IgZWZmaWNhY3kuXG4tIE5vdCBhIHJlcXVlc3QgZm9yIGh1bWFuIHVzZSBvciBzZWxmLWV4cGVyaW1lbnRhdGlvbi5cblxuIyMgU3VnZ2VzdGVkIHVzYWdlXG5cbjEuIFJlYWQgYDAxX0JSSUVGX05PTl9DT05GSURFTlRJQUxfRU4ubWRgLlxuMi4gVXNlIGAwM19FTUFJTF9URU1QTEFURV9FTi5tZGAgYXMgdGhlIGZpcnN0LWNvbnRhY3QgZW1haWwuXG4zLiBTaGFyZSB0aGUgZnVsbCBpbnRlcm5hbCBwYWNrZXQgb25seSBpZiB0aGUgZXhwZXJ0IGFza3MgZm9yIGRldGFpbHMuXG40LiBEbyBub3QgaW5jbHVkZSBwYXNzd29yZHMsIHByaXZhdGUgbGlua3MsIHVucHVibGlzaGVkIHNlcXVlbmNlcywgb3IgY29uZmlkZW50aWFsIElQLlxuXG4jIyBSZWNvbW1lbmRlZCBmaXJzdC1jb250YWN0IHBvc2l0aW9uaW5nXG5cbkxlYWQgd2l0aCBwZXB0aWRlLUhMQSAvIHRpc3N1ZS1ldmlkZW5jZSBxdWVzdGlvbnMsIG5vdCBNQzJSLiBNQzJSIGlzIGluY2x1ZGVkIG9ubHkgYXMgYSBoaWdoLXJpc2sgY29udHJvbCBjYXNlIGR1ZSB0byBBQ1RIIHJlY2VwdG9yIGJpb2xvZ3kuXG5cbiMjIERlc2lyZWQgZXhwZXJ0IGFuc3dlclxuXG5BIHNob3J0IGFuc3dlciBpcyBlbm91Z2g6XG4tIGtlZXAgYXMgQU1CRVIsXG4tIGRpc2NhcmQsXG4tIG5lZWRzIHRpc3N1ZS9wcm90ZWluIGV2aWRlbmNlLFxuLSBuZWVkcyBpbW11bm9wZXB0aWRvbWljcy9NUyxcbi0gYmlvbG9naWNhbGx5IGltcGxhdXNpYmxlLFxuLSB3cm9uZyBtb2RhbGl0eSxcbi0gbmVlZHMgZW5kb2NyaW5lL3BoYXJtYWNvbG9neSByZXZpZXcuXG5cIlwiXCJcblxuXG5kZWYgbm93KCkgLT4gc3RyOlxuICAgIHJldHVybiBkYXRldGltZS5ub3coKS5pc29mb3JtYXQodGltZXNwZWM9XCJzZWNvbmRzXCIpXG5cblxuZGVmIGVuc3VyZV9zb3VyY2VfZmlsZXMoKSAtPiBOb25lOlxuICAgIG1pc3NpbmcgPSBbXVxuICAgIGZvciBzcmMsIF9kc3QgaW4gRklMRVNfVE9fSU5DTFVERTpcbiAgICAgICAgaWYgbm90IChQUk9KRUNUX1JPT1QgLyBzcmMpLmV4aXN0cygpOlxuICAgICAgICAgICAgbWlzc2luZy5hcHBlbmQoc3JjKVxuICAgIGlmIG1pc3Npbmc6XG4gICAgICAgIHJhaXNlIFJ1bnRpbWVFcnJvcihcbiAgICAgICAgICAgIFwiTWlzc2luZyByZXF1aXJlZCBmaWxlcy4gUnVuIHYzMC4xIGFuZCB2MzAuMS4xIGZpcnN0LiBNaXNzaW5nOiBcIlxuICAgICAgICAgICAgKyBcIiwgXCIuam9pbihtaXNzaW5nKVxuICAgICAgICApXG5cblxuZGVmIGJ1aWxkX3BhY2thZ2UoKSAtPiBkaWN0OlxuICAgIGVuc3VyZV9zb3VyY2VfZmlsZXMoKVxuXG4gICAgaWYgUEFDS0FHRV9ESVIuZXhpc3RzKCk6XG4gICAgICAgIHNodXRpbC5ybXRyZWUoUEFDS0FHRV9ESVIpXG4gICAgUEFDS0FHRV9ESVIubWtkaXIocGFyZW50cz1UcnVlLCBleGlzdF9vaz1UcnVlKVxuXG4gICAgaW5jbHVkZWQgPSBbXVxuICAgIGZvciBzcmMsIGRzdCBpbiBGSUxFU19UT19JTkNMVURFOlxuICAgICAgICBzcmNfcGF0aCA9IFBST0pFQ1RfUk9PVCAvIHNyY1xuICAgICAgICBkc3RfcGF0aCA9IFBBQ0tBR0VfRElSIC8gZHN0XG4gICAgICAgIHNodXRpbC5jb3B5MihzcmNfcGF0aCwgZHN0X3BhdGgpXG4gICAgICAgIGluY2x1ZGVkLmFwcGVuZChzdHIoZHN0X3BhdGgucmVsYXRpdmVfdG8oUFJPSkVDVF9ST09UKSkpXG5cbiAgICByZWFkbWVfcGF0aCA9IFBBQ0tBR0VfRElSIC8gXCJSRUFETUVfUEFDS0FHRS5tZFwiXG4gICAgcmVhZG1lX3BhdGgud3JpdGVfdGV4dChSRUFETUUsIGVuY29kaW5nPVwidXRmLThcIilcbiAgICBpbmNsdWRlZC5pbnNlcnQoMCwgc3RyKHJlYWRtZV9wYXRoLnJlbGF0aXZlX3RvKFBST0pFQ1RfUk9PVCkpKVxuXG4gICAgbWFuaWZlc3QgPSB7XG4gICAgICAgIFwiZ2VuZXJhdGVkX2F0XCI6IG5vdygpLFxuICAgICAgICBcInBhY2thZ2VcIjogXCJDT05OX0NVUkVfVjMwXzFfMl9FWFBFUlRfUkVWSUVXX1BBQ0tBR0VcIixcbiAgICAgICAgXCJjb25maWRlbnRpYWxpdHlcIjogXCJub24tY29uZmlkZW50aWFsIHJldmlldy1vbmx5IHBhY2thZ2VcIixcbiAgICAgICAgXCJub3RfbGFiX3JlYWR5XCI6IFRydWUsXG4gICAgICAgIFwibm90X2NsaW5pY2FsXCI6IFRydWUsXG4gICAgICAgIFwibm90X3RyZWF0bWVudF9yZWNvbW1lbmRhdGlvblwiOiBUcnVlLFxuICAgICAgICBcImZpbGVzXCI6IGluY2x1ZGVkLFxuICAgIH1cbiAgICBtYW5pZmVzdF9wYXRoID0gUEFDS0FHRV9ESVIgLyBcIk1BTklGRVNULmpzb25cIlxuICAgIG1hbmlmZXN0X3BhdGgud3JpdGVfdGV4dChqc29uLmR1bXBzKG1hbmlmZXN0LCBpbmRlbnQ9MiwgZW5zdXJlX2FzY2lpPUZhbHNlKSwgZW5jb2Rpbmc9XCJ1dGYtOFwiKVxuICAgIGluY2x1ZGVkLmFwcGVuZChzdHIobWFuaWZlc3RfcGF0aC5yZWxhdGl2ZV90byhQUk9KRUNUX1JPT1QpKSlcblxuICAgIGlmIFpJUF9QQVRILmV4aXN0cygpOlxuICAgICAgICBaSVBfUEFUSC51bmxpbmsoKVxuICAgIHdpdGggemlwZmlsZS5aaXBGaWxlKFpJUF9QQVRILCBcIndcIiwgY29tcHJlc3Npb249emlwZmlsZS5aSVBfREVGTEFURUQpIGFzIHpmOlxuICAgICAgICBmb3IgcGF0aCBpbiBQQUNLQUdFX0RJUi5yZ2xvYihcIipcIik6XG4gICAgICAgICAgICBpZiBwYXRoLmlzX2ZpbGUoKTpcbiAgICAgICAgICAgICAgICB6Zi53cml0ZShwYXRoLCBwYXRoLnJlbGF0aXZlX3RvKFBBQ0tBR0VfRElSLnBhcmVudCkpXG5cbiAgICBzdW1tYXJ5X3BhdGggPSBSRVNVTFRTIC8gXCJ2MzBfMV8yX291dHJlYWNoX3BhY2thZ2Vfc3VtbWFyeS5qc29uXCJcbiAgICBSRVNVTFRTLm1rZGlyKHBhcmVudHM9VHJ1ZSwgZXhpc3Rfb2s9VHJ1ZSlcbiAgICBzdW1tYXJ5ID0ge1xuICAgICAgICAqKm1hbmlmZXN0LFxuICAgICAgICBcImZvbGRlclwiOiBzdHIoUEFDS0FHRV9ESVIucmVsYXRpdmVfdG8oUFJPSkVDVF9ST09UKSksXG4gICAgICAgIFwiemlwXCI6IHN0cihaSVBfUEFUSC5yZWxhdGl2ZV90byhQUk9KRUNUX1JPT1QpKSxcbiAgICB9XG4gICAgc3VtbWFyeV9wYXRoLndyaXRlX3RleHQoanNvbi5kdW1wcyhzdW1tYXJ5LCBpbmRlbnQ9MiwgZW5zdXJlX2FzY2lpPUZhbHNlKSwgZW5jb2Rpbmc9XCJ1dGYtOFwiKVxuICAgIHJldHVybiBzdW1tYXJ5XG5cblxuZGVmIG1haW4oKSAtPiBpbnQ6XG4gICAgc3VtbWFyeSA9IGJ1aWxkX3BhY2thZ2UoKVxuICAgIHByaW50KGpzb24uZHVtcHMoc3VtbWFyeSwgaW5kZW50PTIsIGVuc3VyZV9hc2NpaT1GYWxzZSkpXG4gICAgcmV0dXJuIDBcblxuXG5pZiBfX25hbWVfXyA9PSBcIl9fbWFpbl9fXCI6XG4gICAgcmFpc2UgU3lzdGVtRXhpdChtYWluKCkpXG4iLCAidjMwX3Jlc2VhcmNoL291dHJlYWNoX3BhY2thZ2VfY2xpLnB5IjogImZyb20gdjMwX3Jlc2VhcmNoLm91dHJlYWNoX3BhY2thZ2UuYnVpbGRlciBpbXBvcnQgbWFpblxuXG5pZiBfX25hbWVfXyA9PSBcIl9fbWFpbl9fXCI6XG4gICAgcmFpc2UgU3lzdGVtRXhpdChtYWluKCkpXG4iLCAicnVuX3YzMF8xXzJfYnVpbGRfb3V0cmVhY2hfcGFja2FnZS5iYXQiOiAiQGVjaG8gb2ZmXG5jZCAvZCBcIiV+ZHAwXCJcbmVjaG8gQ09OTi1DVVJFIHYzMC4xLjIgLSBCdWlsZGluZyBub24tY29uZmlkZW50aWFsIGV4cGVydCBvdXRyZWFjaCBwYWNrYWdlXG5weXRob24gLW0gdjMwX3Jlc2VhcmNoLm91dHJlYWNoX3BhY2thZ2VfY2xpXG5wYXVzZVxuIiwgImRvY3MvVjMwXzFfMl9PVVRSRUFDSF9QQUNLQUdFX1JFQURNRS5tZCI6ICIjIENPTk4tQ1VSRSB2MzAuMS4yIC0gT3V0cmVhY2ggUGFja2FnZVxuXG5UaGlzIHBoYXNlIGJ1aWxkcyBhIHJldmlldy1vbmx5LCBub24tY29uZmlkZW50aWFsIG91dHJlYWNoIHBhY2thZ2UgZnJvbSB2MzAuMS4xIG91dHB1dHMuXG5cbiMjIFJ1blxuXG5gYGBiYXNoXG5weXRob24gLW0gdjMwX3Jlc2VhcmNoLm91dHJlYWNoX3BhY2thZ2VfY2xpXG5gYGBcblxub3I6XG5cbmBgYGJhdFxucnVuX3YzMF8xXzJfYnVpbGRfb3V0cmVhY2hfcGFja2FnZS5iYXRcbmBgYFxuXG4jIyBPdXRwdXRcblxuLSBGb2xkZXI6IGB2MzBfcmVzZWFyY2gvb3V0cmVhY2hfcGFja2FnZS9DT05OX0NVUkVfVjMwXzFfMl9FWFBFUlRfUkVWSUVXX1BBQ0tBR0UvYFxuLSBaSVA6IGB2MzBfcmVzZWFyY2gvb3V0cmVhY2hfcGFja2FnZS9DT05OX0NVUkVfVjMwXzFfMl9FWFBFUlRfUkVWSUVXX1BBQ0tBR0UuemlwYFxuLSBTdW1tYXJ5OiBgdjMwX3Jlc2VhcmNoL3Jlc3VsdHMvdjMwXzFfMl9vdXRyZWFjaF9wYWNrYWdlX3N1bW1hcnkuanNvbmBcblxuIyMgUnVsZVxuXG5UaGUgcGFja2FnZSBpcyByZXZpZXctb25seS4gSXQgbXVzdCBub3QgYmUgcHJlc2VudGVkIGFzIGN1cmUsIHRyZWF0bWVudCwgdmFsaWRhdGVkIGNhbmRpZGF0ZSwgbGFiLXJlYWR5IHBhY2thZ2UsIG9yIGNsaW5pY2FsIHJlY29tbWVuZGF0aW9uLlxuIiwgInRlc3RzL3Rlc3RfdjMwXzFfMl9vdXRyZWFjaF9wYWNrYWdlLnB5IjogImZyb20gdjMwX3Jlc2VhcmNoLm91dHJlYWNoX3BhY2thZ2UuYnVpbGRlciBpbXBvcnQgYnVpbGRfcGFja2FnZVxuXG5cbmRlZiB0ZXN0X291dHJlYWNoX3BhY2thZ2VfYnVpbGRzKCk6XG4gICAgc3VtbWFyeSA9IGJ1aWxkX3BhY2thZ2UoKVxuICAgIGFzc2VydCBcInppcFwiIGluIHN1bW1hcnlcbiAgICBhc3NlcnQgc3VtbWFyeVtcIm5vdF9sYWJfcmVhZHlcIl0gaXMgVHJ1ZVxuIn0=').decode("utf-8"))

def fail(msg: str) -> None:
    raise SystemExit(f"[FAIL] {msg}")

def info(msg: str) -> None:
    print(f"[INFO] {msg}")

def ok(msg: str) -> None:
    print(f"[OK]   {msg}")

if not (ROOT / ".git").exists():
    fail(f"No parece ser la raiz del repo Git: {ROOT}")

def write_file(path: str, content: str) -> None:
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    old = p.read_text(encoding="utf-8") if p.exists() else None
    if old == content:
        ok(f"sin cambios: {path}")
        return
    p.write_text(content, encoding="utf-8")
    ok(f"escrito: {path}")

def patch_text(path: str, fn) -> None:
    p = ROOT / path
    if not p.exists():
        info(f"omitido, no existe: {path}")
        return
    text = p.read_text(encoding="utf-8")
    new = fn(text)
    if new != text:
        p.write_text(new, encoding="utf-8")
        ok(f"parchado: {path}")
    else:
        ok(f"sin cambios: {path}")

for path, content in FILES.items():
    write_file(path, content)

def patch_v30_panel(text: str) -> str:
    if "from v30_research.outreach_package.builder import build_package as build_outreach_package" not in text:
        marker = "from v30_research.external_brief.generator import generate as generate_external_brief\n"
        if marker in text:
            text = text.replace(marker, marker + "from v30_research.outreach_package.builder import build_package as build_outreach_package\n")
        else:
            text = text.replace(
                "from v30_research.planner import DOC_REPORT, JSON_OUT, RESULTS, run_v30_plan\n",
                "from v30_research.planner import DOC_REPORT, JSON_OUT, RESULTS, run_v30_plan\nfrom v30_research.outreach_package.builder import build_package as build_outreach_package\n",
            )
    if "Paquete ZIP" not in text and 'Brief externo' in text:
        text = text.replace(
            'self._button(toolbar, "Brief externo", self._generate_external_brief, "#0891b2").pack(side="left", padx=4)\n',
            'self._button(toolbar, "Brief externo", self._generate_external_brief, "#0891b2").pack(side="left", padx=4)\n'
            '        self._button(toolbar, "Paquete ZIP", self._build_outreach_package, "#0f766e").pack(side="left", padx=4)\n',
        )
    if "def _build_outreach_package" not in text and "    def _open_path(self, path: Path):" in text:
        method = (
            "    def _build_outreach_package(self):\n"
            "        try:\n"
            "            self._clear()\n"
            "            self._write(\"Construyendo paquete ZIP no confidencial...\")\n"
            "            summary = build_outreach_package()\n"
            "            self._write(\"OK - Paquete creado.\")\n"
            "            for k, v in summary.items():\n"
            "                if isinstance(v, (str, int, bool)):\n"
            "                    self._write(f\"{k}: {v}\")\n"
            "            self._write(\"\")\n"
            "            self._write(\"ZIP listo para revision manual, no envio automatico.\")\n"
            "        except Exception as exc:\n"
            "            messagebox.showerror(\"V30.1.2 Outreach Package\", str(exc))\n\n"
        )
        text = text.replace("    def _open_path(self, path: Path):\n", method + "    def _open_path(self, path: Path):\n")
    return text

patch_text("gui/v30_research_panel.py", patch_v30_panel)

stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
handoff = ROOT / "docs" / "AI_HANDOFF.md"
if handoff.exists():
    with handoff.open("a", encoding="utf-8") as f:
        f.write(
            "\n## " + stamp + " - V30.1.2 Outreach Package\n\n"
            "Cambios realizados:\n"
            "- Creado builder `v30_research/outreach_package/`.\n"
            "- Creado paquete no confidencial de revision experta en carpeta y ZIP.\n"
            "- Integrado boton `Paquete ZIP` en GUI V30.\n"
            "- No envia correos ni publica nada automaticamente.\n"
            "- El paquete mantiene limites: no lab-ready, no clinico, no tratamiento.\n\n"
        )
    ok("AI_HANDOFF.md actualizado")

current = ROOT / "docs" / "AI_CURRENT_TASK.md"
if current.exists():
    current.write_text(
        "# AI_CURRENT_TASK\n\n"
        "Estado: CONN-CURE v30.1.2 Outreach Package implementado.\n\n"
        "Ultima tarea cerrada:\n"
        "- Crear paquete ZIP no confidencial para revision experta.\n"
        "- Integrar boton `Paquete ZIP` en GUI V30.\n\n"
        "Como validar:\n"
        "1. `python -m v30_research.outreach_package_cli`\n"
        "2. Revisar `v30_research/outreach_package/CONN_CURE_V30_1_2_EXPERT_REVIEW_PACKAGE.zip`\n"
        "3. Abrir `README_PACKAGE.md` dentro de la carpeta.\n\n"
        "Regla:\n"
        "- Revision manual antes de enviar. No envio automatico.\n",
        encoding="utf-8",
    )
    ok("AI_CURRENT_TASK.md actualizado")

info("Validando Python...")
compile_targets = [
    "v30_research/outreach_package/builder.py",
    "v30_research/outreach_package_cli.py",
]
if (ROOT / "gui" / "v30_research_panel.py").exists():
    compile_targets.append("gui/v30_research_panel.py")
subprocess.run(["python", "-m", "py_compile", *compile_targets], check=True)
ok("py_compile OK")

info("Regenerando dependencias previas...")
subprocess.run(["python", "-m", "v30_research.executors_cli", "--task", "T06"], check=True)
subprocess.run(["python", "-m", "v30_research.external_brief_cli"], check=True)

info("Construyendo paquete outreach...")
subprocess.run(["python", "-m", "v30_research.outreach_package_cli"], check=True)
ok("Paquete outreach construido")

info("Validando git diff...")
subprocess.run(["git", "diff", "--check"], check=True)
ok("git diff --check OK")

print()
print("=" * 72)
print("V30.1.2 Outreach Package instalado localmente.")
print("Archivos clave:")
print("  v30_research/outreach_package/CONN_CURE_V30_1_2_EXPERT_REVIEW_PACKAGE/")
print("  v30_research/outreach_package/CONN_CURE_V30_1_2_EXPERT_REVIEW_PACKAGE.zip")
print()
print("Siguiente:")
print("  git status --short")
print("  git add .")
print('  git commit -m "v30.1.2: build non-confidential outreach package"')
print("  git push")
print("=" * 72)

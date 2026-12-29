"""Stage the x64 WebView2 SDK redistributables. Runtime is provided by Windows."""

from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

VERSION = "1.0.3650.58"
URL = f"https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/{VERSION}/microsoft.web.webview2.{VERSION}.nupkg"
DIGEST = "911a472128c82ac8baa0c486c23342cc9dd6e7dc50d754e676726642ca065c60"
PARTS = (
    "lib/net462/Microsoft.Web.WebView2.Core.dll",
    "runtimes/win-x64/native/WebView2Loader.dll",
    "LICENSE.txt",
)


def prepare():
    root = Path(__file__).resolve().parents[1] / ".local"
    sdk = root / "webview2.nupkg"
    target = root / "WebView2"
    target.mkdir(parents=True, exist_ok=True)
    if not sdk.exists() or sha256(sdk.read_bytes()).hexdigest() != DIGEST:
        with urlopen(URL, timeout=90) as response:
            data = response.read()
        if sha256(data).hexdigest() != DIGEST:
            raise ValueError("Unexpected WebView2 SDK digest")
        sdk.write_bytes(data)
    with ZipFile(sdk) as archive:
        for name in PARTS:
            (target / Path(name).name).write_bytes(archive.read(name))
    return target


if __name__ == "__main__":
    print(prepare())

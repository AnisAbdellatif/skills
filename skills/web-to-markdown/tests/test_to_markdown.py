import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from to_markdown import to_markdown

md = to_markdown("<body><header>Site</header><main><article><header><h1>Data Engineer</h1><p>Acme</p></header>"
                 "<p>Python</p><nav>menu</nav></article></main></body>")
assert "# Data Engineer" in md and "Acme" in md and "Python" in md, md
assert "Site" not in md and "menu" not in md, md
md = to_markdown("<body><form><h1>Role</h1><p>Text</p><select><option>EN</option></select></form></body>")
assert "# Role" in md and "Text" in md and "EN" not in md, md
print("ok")

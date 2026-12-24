# Developer tool: run after changing anything in icons/. Do not ship it to users.
import hashlib, pathlib, re
root = pathlib.Path(__file__).parent
main = root / "Python_OS_Enhanced.py"
rows = "".join(f'    "{p.stem}": "{hashlib.sha256(p.read_bytes()).hexdigest()}",\n'
               for p in sorted((root / "icons").glob("*.png")))
text = main.read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in text else "\n"
block = ("ICON_HASHES = {\n" + rows + "}").replace("\n", nl)
text, count = re.subn(r"ICON_HASHES = \{.*?\}", lambda m: block, text, count=1, flags=re.S)
main.write_bytes(text.encode("utf-8"))
print("Icons locked." if count else "ICON_HASHES not found.")

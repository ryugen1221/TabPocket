import hashlib, shutil, subprocess, urllib.request, zipfile
from pathlib import Path
root = Path(__file__).resolve().parent
out = root / "out" / "TabPocket-Mac"
out.mkdir(exist_ok=True, parents=True)
modules = root / "node_modules"
task = root / "hand.task"
if not task.exists():
    urllib.request.urlretrieve("https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task", task)
if hashlib.sha256(task.read_bytes()).hexdigest() != "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1":
    raise ValueError("Unexpected hand model")
shutil.copyfile(modules / "@mediapipe/tasks-vision/wasm/vision_wasm_internal.js", root / "loader.txt")
for src, dest in [("pitch", "model"), ("vision", "vision")]:
    subprocess.run(["node", "-e", "require('esbuild').buildSync({entryPoints:[process.argv[1]],bundle:true,minify:true,loader:{'.bin':'binary','.task':'binary','.wasm':'binary'},outfile:process.argv[2]})", "--", src+".js", str(out / (dest+".js"))], cwd=root, check=True)
files = {"Start.html": root/"Start.html", "score.js": root/"score.js", "Readme.txt": root/"Readme.txt",
         "Creek.wav": root.parent/"demo/Creek.wav", "UPSTREAM-LICENSE.txt": root.parent/"UPSTREAM-LICENSE.txt",
         "Apache-2.0.txt": modules/"@spotify/basic-pitch/LICENSE", "mp4box-LICENSE.txt": modules/"mp4box/LICENSE"}
for name, src in files.items():
    shutil.copyfile(src, out/name)
import base64
(out/"demo.js").write_text("window.demo='"+base64.b64encode((out/"Creek.wav").read_bytes()).decode()+"'", encoding="ascii")
with zipfile.ZipFile(out.parent/"TabPocket-Mac-0.1.zip","w",zipfile.ZIP_DEFLATED) as z:
    for name in [*files,"demo.js","model.js","vision.js"]:
        z.write(out/name, out.name+"/"+name)

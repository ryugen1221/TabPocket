from pathlib import Path
import base64,zipfile
root=Path(__file__).resolve().parents[1]
docs=root/'docs'
html=(docs/'studio.html').read_text('utf8')
for name in ('keyword','lawrence'):
    key='audio/'+name+'.mp3'
    html=html.replace(key,'data:audio/mpeg;base64,'+base64.b64encode((docs/key).read_bytes()).decode())
html=html.replace('href="TabPocket-Windows.zip" download>下载 Windows 离线包 ↓','href="https://github.com/ryugen1221/TabPocket">查看项目说明').replace('href="index.html"','href="Player.html"')
with zipfile.ZipFile(docs/'TabPocket-Windows.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('Start.html',html)
    z.writestr('Player.html',(docs/'index.html').read_text('utf8').replace('href="studio.html"','href="Start.html"'))
    for name in ('LICENSE','UPSTREAM-LICENSE.txt','RIGHTS.md'):
        z.write(root/name,name)
    z.writestr('Readme.txt','\ufeff解压全部文件后双击 Start.html，用 Edge 或 Chrome 打开。Player.html 可直接打开对谱页。两首合成片段仅供试听。自动转谱需另装源码和依赖。')

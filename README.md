# 弦听 · Tab Pocket

**[打开工作台](https://ryugen1221.github.io/TabPocket/studio.html)**　·　**[Windows 一键下载](https://ryugen1221.github.io/TabPocket/TabPocket-Windows.zip)**　·　[AI 与版权说明](RIGHTS.md)

下载 ZIP 后选择「全部解压」，双击 **Start.html**，用 Edge 或 Chrome 离线运行。无需安装 Python。试听《劳伦斯先生》和《关键词》各 10 秒，或载入两段自己的音频，按波形定位、切换 A/B、循环 4 秒和慢放。两段本地录音请先对齐起点。点击「打开六线谱对谱工作台」可打开自己的项目、记录疑点、导出反馈。

**AI 辅助制作**　两段试听由程序合成，原曲与演奏参考归各自权利人。仅供效果展示，不含两曲的曲谱或原声。代码 MIT 许可不覆盖试听音乐。下方《溪岸》是对谱工具原有的原创练耳示例。

<details><summary>开发者 · 转谱、左手指法和打印</summary>

离线网页负责试听对照。自动转谱另需按下文准备模型、FFmpeg 和 Python 环境，打印使用 Windows 微软雅黑。用新的输出目录运行以下命令。

```powershell
python -m pip install Pillow
python FlowLab/transcribe.py demo/Creek.wav out/raw --bpm 120
python FlowLab/fingers.py out/raw/score.gp5 out/hand
python FlowLab/render.py out/hand/fingered.gp5 out/print --title Creek
python scripts/package_windows.py
```

转谱保留规整十六分网格与演奏时间，指法检查默认禁用左手拇指，核查按弦冲突。输出是候选稿，需人工核对泛音、装饰音与延音。批量处理可用 python FlowLab/batch.py 输入目录 新输出目录。生成物可能含原声，请勿直接公开。

</details>


**[在线试听《溪岸》](https://ryugen1221.github.io/TabPocket/)** · [下载离线播放器](https://github.com/ryugen1221/TabPocket/raw/refs/heads/main/docs/index.html) · [参考项目](https://github.com/Robinnnnn/yt-guitar-tabs)

弦听是一款开源的吉他指弹对谱工具。你可以跟着滚动的六线谱，来回听同一句的参考音频和谱面回放，把听起来有出入的位置记下来，交给编谱的人复核。

- **手机或电脑试听**　打开上面的在线链接就能练耳、循环跟弹、记录反馈，无需注册。微信里如果播放或下载受限，请用系统浏览器打开。
- **电脑上扒谱**　用 Python 和 FFmpeg 把演奏音频或视频转成双声部 GP5 初稿、MIDI 和试听页，再用独立进程回读乐谱、核查音频。视频指法校准需要另做标定。网页本身不直接转录 MP4、音频或 GP5。

## 用 17 秒听出一个半音

1. 点 **A 参考**，再点 **播放**。听到第 6 秒时，点 **退 3 秒**，切换到 **B 谱面**，再听同一句。戴耳机也可以选 **左右对照**。
2. 点谱面跳到乐句开头，按 **循环 8 秒** 反复听，再按一次取消。绿色表示低音，橙线标出当前播放位置。慢放也会降调。
3. 查看反向核对图。两条曲线显示各自的音量变化，柱子越低，越值得回听。音色也会影响相似度。
4. 听到疑点时暂停，输入备注，点 **记下时间**。关闭或切换项目前，点 **导出反馈** 保存记录。

<details><summary>听完再看答案</summary>

《溪岸》是原创合成示范。第 5.25 秒，谱面回放里有一个音刻意升高了半音。

</details>

## 打开和分享项目

- 转发 https://ryugen1221.github.io/TabPocket/ 即可分享内置示范。自己打开的文件只在本机读取，网址不会随项目改变。
- 用下方流程生成 review.html 后，可以直接用浏览器打开，或在在线页点 **打开项目** 选择该文件。
- 点 **导出分享版**，把 TabPocket-Share.html 发给朋友。对方下载后用浏览器打开即可离线试听。文件包含标题、说明、两轨音频、六线谱和分析数据，请确认分享权限。反馈记录要另行导出。

## 分享与署名约定

在线播放器的「导出分享版」会把署名写入 HTML 的 copyright 元数据、项目数据和滚动六线谱水印。导出前请确认你有权分享两轨音频与谱面，填写可公开的名字或昵称。每次导出都要重新确认。

| 作品类型 | 必填信息 | 分享文件中的使用说明 |
| --- | --- | --- |
| 视频扒谱（含 AI 辅助） | 原曲名、原作者、参考编演者、原视频网址、本谱制作者 | 仅供非商业交流，未经原作者及相关权利人同意禁止商用 |
| 自行改编他人作品 | 同上，网址指向实际参考作品或演奏 | 同上 |
| 完全原创，含自制音源 | 曲名、作者、编演者、制谱人，未发布可不填网址 | 保留权利，商用须获作者同意 |

请优先使用原发布链接，避免带入私密访问参数。再次转发请保留出处并标明修改。想用于付费教学、销售谱面或其他商业用途，请另行取得相应授权并留存记录。勾选声明只用于确认分享权限，不代表获得商用授权。

这些是分享内容的使用约定。项目代码的 MIT 许可保持不变。网页只在本机核对必填项和链接格式，不核实作者身份、授权或链接内容。水印可被编辑，并非防复制措施。本地制谱、GP5、MIDI 和初稿试听页不加水印。用浏览器导出分享版才会附上这些信息。

## 来源与贡献

感谢 [Robinnnnn](https://github.com/Robinnnnn) 和 [YT Guitar Tabs contributors](https://github.com/Robinnnnn/yt-guitar-tabs)。参考版本为 [03b4e2a](https://github.com/Robinnnnn/yt-guitar-tabs/tree/03b4e2a1e1d957bed138925c0b02e874bd3d84a3)，启发了音频初稿、视觉校验与同步导出的流程。保留[上游 MIT 声明](UPSTREAM-LICENSE.txt)。本项目独立实现，未同步上游网站、曲库、付费服务或 GAPS 权重。这里新增了分进程验谱、频峰复查、独立审阅结果合并、手部投影校准和离线反馈页。

音高检测使用 [Spotify Basic Pitch](https://github.com/spotify/basic-pitch)，手部检测使用 [MediaPipe](https://github.com/google-ai-edge/mediapipe)，工程读写使用 [PyGuitarPro](https://github.com/Perlence/PyGuitarPro)。第三方组件和权重各自遵循原许可证。本仓库原创代码按 [MIT](LICENSE) 提供。

## 快速运行

建议 Python 3.11 或 3.12，先安装 FFmpeg 并确保 ffmpeg 在 PATH 中。在空的虚拟环境里运行下面的命令。示例从已整理的 CSV 开始，无需任何模型或 API 密钥。

~~~sh
python -m pip install -r requirements.txt
python scripts/pipeline.py demo/Creek.wav runs/first --csv demo/demo.csv --bpm 120 --audit
python -m unittest discover -s tests -v
~~~

打开 runs/first/review.html 或 runs/first/qa/report.html。示例预期为 64 个起音，结构阻断 0，第 5.25 秒需复听。每次运行使用新目录。qa/report.json 含文件哈希、复听时间、冲突及结构检查。qa/peaks.csv 为逐音局部频峰。正常退出为 0，结构冲突退出 2；在 --audit 后追加 --strict 可把待复听项也视为未通过。CI 另会改变一个品位，验证回读器确实拦截。

## 自己的录音

~~~sh
python -m pip download basic-pitch==0.4.0 --no-deps --only-binary=:all: -d private
python scripts/models.py --wheel private/basic_pitch-0.4.0-py2.py3-none-any.whl
python scripts/pipeline.py private/take.mp4 runs/take --meter 6/8 --bpm 96 --tuning 40,45,50,55,59,64 --capo 0 --audit
~~~

将 wheel 名换成实际下载文件名。模型在本机校验哈希后保存。调弦按六弦至一弦输入未加变调夹的 MIDI，速度按四分音符计。可加 --start 34 --seconds 15 只检查一段。脚本使用固定节拍网格，无法自动恢复所有变拍或自由速度；同弦冲突会尝试细分到 32 或 64 分音符。notes.csv 中的 start/end 为片段内秒数。修正副本后可用 --csv 重跑。试听音源由事件表合成，不能替代实际 Guitar Pro 播放检查。

## 视觉与校准

~~~sh
python -m pip install -r requirements-vision.txt
python scripts/models.py --hands
python scripts/hands.py private/take.mp4 runs/shot --start 0 --seconds 15 --points 1310,536,1320,587,866,595,871,656
python scripts/calibrate.py runs/shot/fingers.csv private/labels.csv runs/cal --holdout 2
~~~

坐标只演示格式，必须在每个镜头首帧重新标定。依次提供琴枕六弦、一弦、十二品六弦、一弦的像素坐标。手部追踪使用平面投影和光流，适合固定机位。检查叠图后，用独立确认的指尖接触点创建 labels.csv，列为 time,finger,fret,string。time 是原视频秒数，finger 为 1–4。至少三个拟合样本，另留时间靠后的验证样本。拟合品位和弦序的中位偏差，在留出数据上要求两轴平均绝对误差均不增加且至少一轴改善。校准失败仅保留 JSON；通过后以 --fingers runs/cal/fingers.csv 在 --audit 前传入。指尖投影是候选证据，评分未经概率校准，不能证明实际发音。

## 独立盲审

~~~sh
python scripts/packet.py private/take.mp4 runs/packet --times 4.1,6.2 --crop 730,422,690,325
python scripts/verify_draft.py runs/take private/take.mp4 --out runs/recheck --review reviewer1=private/observations.json
~~~

先检查裁切范围，再自行决定是否把材料交给其他审阅者。程序不会调用第三方 AI 服务。审阅者只看原始帧，填回 observations.json，字段见导出的说明。可多次传入 --review。复检节选时补上相同的 --start。音高支持、和弦假设、品位区间各自独立。结构通过只说明文件与事件表相符，不能保证没漏音或指法正确。

## 发布

GitHub Pages 使用 main 分支的 /docs 目录。仅发布原创示范。不要把 private、runs、身份凭据、个人视频、未授权演奏或模型权重加入版本控制。


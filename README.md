# 弦听 · Tab Pocket

[下载独立 HTML](docs/index.html) · [上游参考](https://github.com/Robinnnnn/yt-guitar-tabs)

将一段指弹演奏转成可编辑的双声部 GP5、MIDI 和可离线试听的对照页。生成后启动独立进程，重新读谱、检查音频、合并视觉盲审结果。代码和 17 秒原创练耳示范可分别使用。

## 先听一个错误

在浏览器打开 docs/index.html，按播放，在第 5.25 秒附近切换 A 与 B。《溪岸》示范特意将一个音升高半音。可以降速、循环、点击时间线、导出带时间的反馈。降速会降调。用“打开项目”导入本机生成的 review.html，分享前检查标题、备注与两轨音频的使用权限。网页在浏览器内运行，不上传项目。音视频转录需要在本机运行 Python。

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


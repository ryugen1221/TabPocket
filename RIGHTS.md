# AI 辅助制作与版权说明

本项目由人提出演奏目标、选择参考版本并反馈听感，AI 辅助完成代码、音符候选、指法分析、节奏调整和音色设计。示范来自程序合成，可能与原演奏不同。未使用原演奏音轨作公开试听。AI 标记不表示原作者参与、认可或已授权本项目。

| 合成试听 | 原作 | 演奏参考 | 处理 |
| --- | --- | --- | --- |
| Merry Christmas Mr. Lawrence | 坂本龙一 | [YueYang Hua](https://www.bilibili.com/video/BV1aPCtzxEUd/) | 闷扫至旋律回归，10 秒 |
| 关键词 | 林俊杰作曲 | [黄小翔](https://www.youtube.com/watch?v=vOsDBf8yDUE) | 指弹合成稿节选，10 秒 |

原曲、参考编配及演奏权利归各自权利人。两段试听仅作工具效果展示，不提供相关曲谱、事件文件、原始录音或可还原谱面的项目。项目未取得可供下游使用的曲目许可，不授予对曲目的商业使用或再分发权。涉及授权或署名问题，请通过 [GitHub Issues](https://github.com/ryugen1221/TabPocket/issues) 联系维护者。

MIT 适用于本项目自有代码，不涵盖这两段试听及第三方作品。《劳伦斯先生》采用 [Meta Nylon Guitar](https://github.com/facebookincubator/Meta-open-sound/tree/main/systems/instruments/meta-nylon-guitar)（CC0）和 [nbrosowsky / tonejs-instruments](https://github.com/nbrosowsky/tonejs-instruments/tree/master/samples/guitar-acoustic)（[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)）音源，已裁切、移调、滤波及混音。采样许可独立保留。

算法参考 [Robinnnnn / yt-guitar-tabs](https://github.com/Robinnnnn/yt-guitar-tabs)，保留 UPSTREAM-LICENSE.txt。工作台导出时请如实填写来源和创作者，确认有权分享。公开包仅含前端工作台、两段试听、已有原创练耳示例与说明。

## macOS 自动扒谱试用版

Mac 版离线包独立提供自写记谱界面、原创示例《溪岸》和本地推理组件，不含两首改编试听。AI 辅助开发，转录结果为候选稿。Spotify Basic Pitch、TensorFlow.js 和 Google MediaPipe 的许可说明见包内 Apache-2.0.txt，MP4Box.js 见 mp4box-LICENSE.txt。第三方组件不适用本仓库的 MIT 许可。

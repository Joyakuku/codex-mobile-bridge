# 项目级 Agent Skills

这里维护两项 Skill 的项目版本。下表提交标识上游基线，入口中的项目说明随本仓库维护。先读[开发导航](../../AGENTS.md)，再按任务选用对应的 `SKILL.md`。

| Skill | 用途 | 来源提交 |
| --- | --- | --- |
| [write-notes-like-deepseek](write-notes-like-deepseek/SKILL.md) | 记录非平凡决定、备选方案、后果和验证；校验脚本见 `scripts/`。 | [czm15053/write-notes-like-deepseek@72573a5](https://github.com/czm15053/write-notes-like-deepseek/commit/72573a5b179de7798bbb7c4aeacdc0df6bf62439) |
| [apple-design](apple-design/SKILL.md) | 评审鸿蒙、Apple 和跨平台界面的可读性、层级、触控、无障碍与明暗主题。 | [dickwu/apple-design-skill@ab027f0](https://github.com/dickwu/apple-design-skill/commit/ab027f02f51572fcf494cbc182dd26b888a1d2bd) |

## 在本项目中使用

- 鸿蒙以[前端维护规范](../../docs/frontend-maintenance.md)为准。HIG 用于发现问题，建议需落到 ArkUI、实际设备和现有交互。旧网页、其他平台控件和示例框架不决定鸿蒙实现。
- [决策笔记](../notes/)解释取舍。先查后续替代关系和现有实现，再更新所属记录。保留仍有价值的历史理由与封存原文，移除已被吸收的提案。部署只看[私网说明](../../docs/tailscale.md)。
- 封存笔记保留归档时的相对路径。遇到失效的笔记链接，在 [implemented](../notes/implemented/) 下按原分类和文件名查找目标，保持封存原文与校验封印不变。
- 升级时逐项审阅上游变化，保留项目适用范围，核对脚本、引用和许可证，更新来源提交并运行 `npm run verify-notes`。

## 来源与许可

`write-notes-like-deepseek` 上游 README 声明 MIT；该固定提交没有 README 所链接的 `LICENSE` 文件。Apple Design Skill 自带 MIT 许可证，保留在其目录中。项目副本不会自动跟随上游变化；更新必须审阅差异并显式调整来源提交。

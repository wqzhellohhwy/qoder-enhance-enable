# Qoder 优化输入增强工具

让 Qoder 的"优化输入"（Prompt Enhance）功能**绕过官方每日配额**：
请求改为**客户端直连自定义模型 API**（如 DeepSeek），无限次使用、消耗自己的 token。
同时解除按钮的本地字数限制。实测通过：DeepSeek 平台计费刷新确认。

## 项目背景

Qoder 输入框旁的"优化输入"按钮（`promptEnhance`）存在三处限制：

1. **本地字数限制**：输入 <3 字符或 >1000 字符时按钮禁用（3 个窗口副本）
2. **通道缺陷**：请求仅在 `SHOW_MODEL_SELECTOR` 特性开关开启时才附带自定义模型元数据
   （`_meta`）；实测 cosy 下发的特性配置不含 `showModelSelector` → 请求从不带 `_meta`
3. **官方配额**：cosy 的 `EnhancePrompt` 与 `remote_model`（官方模型模块）同区编译，
   配额门禁在 cosy/云端（`remote_model.handleQuotaExhausted` + `auth/user.ReadQuotaCache`），
   客户端传 `_meta`/`extra.customModel` 均被忽略，仍走官方通道
   （错误码 110/113：无上下文会话或配额不足时直接拒绝）

## 核心功能

- **P-A（3 副本）**：解除 <3 字符禁用（`z = r || e.trim().length<3` → `z = r`）
- **P-B（3 副本）**：解除 >1000 字符禁用（`$ = e.length > 常量` → `$ = false`）
- **P-C（3 副本）**：无条件调用 `resolvePromptModelMeta`（移除 `SHOW_MODEL_SELECTOR` 条件），
  请求始终携带自定义模型 `_meta`（provider/model/api_key）
- **P-D（3 副本）**：`extra.customModel = {name, value}`（普通聊天同款字段）
- **P-E（3 副本）**：**客户端本地 BYOK 增强**——用 `_meta.CUSTOM_MODEL.parameters.api_key`
  直接 `fetch` OpenAI 兼容端点（provider=deepseek 时默认
  `https://api.deepseek.com/chat/completions`），成功即替换输入框并 return，
  失败 fallback 原 extension 链路（官方通道）

**验证结论**：stub 运行通过 + 真机日志确认（点击时刻 `resolvePromptModelMeta`
仅 1 次 = 无 fallback；失败会触发第 2 次调用）；DeepSeek 平台计费刷新确认消耗。

## 技术栈

- Python 3（标准库，无第三方依赖）
- Webpack 混淆 JS 逆向分析（单行 bundle、cosy Go 二进制字符串分析）
- BAT 入口（管理员运行）

## 快速开始

前置条件：

1. Windows + Qoder 桌面版
2. Qoder 已配置自定义模型（BYOK，如 DeepSeek，`aicoding.customModels`）
3. 完全退出 Qoder（含系统托盘）

```bat
:: 1. 右键以管理员身份运行（写 Program Files）
patch_qoder_enhance.bat

:: 2. 重启 Qoder
:: 3. 有上下文的会话中输入内容 -> 点优化输入 -> 直接调用你的 DeepSeek
```

脚本输出 `[3/3] 读回验证通过` 即成功（15 处 patch：P-A~P-E × 3 副本）。

## 使用方法

### patch 脚本用法与运行前提

| 项 | 说明 |
|---|---|
| 运行前提 | Qoder 完全退出；管理员权限（写 Program Files）；已配置 BYOK 自定义模型 |
| 幂等性 | 重复运行自动跳过已 patch 项，不会重复修改 |
| 自动备份 | 每次运行生成 `agents-window.desktop.main.js.bak_enhance_时间戳` |
| 读回验证 | 输出 `[3/3]` 且全部 NEW 标记存在即成功 |

**路径探测**（可移植）：`--js <bundle路径>` > 环境变量 `QODER_INSTALL_DIR` > 常见安装位置
（Program Files / Program Files (x86) / %LOCALAPPDATA%\Programs）。

```bat
:: 非标准安装
python patch_qoder_enhance.py --js "D:\Apps\Qoder\resources\app\out\lingma\agents-window\agents-window.desktop.main.js"
```

### 回滚脚本用法、验证步骤及注意事项

**方式一：精确逆向（推荐）**

```bat
:: 1. 完全退出 Qoder
:: 2. 右键以管理员身份运行
rollback_qoder_enhance.bat    :: 还原本仓库全部 patch（P-A~P-E）
```

脚本逐条逆向替换（不依赖备份文件），自动：
- 备份当前状态（`.bak_enhance_reverted_时间戳`）
- 读回验证：原始代码段全部恢复、无 patch 残留
- 幂等：已回滚时提示"无需操作"

**方式二：从备份恢复（兜底）**

```bat
rollback_qoder_all.bat        :: 统一回滚 compact+enhance（本仓库 + 压缩仓库）
```

> 注：`rollback_qoder_all.bat` 位于 compact 项目仓库（qoder-compact-enable），
> 用于同时还原两个项目的全部 patch。

**验证步骤**（回滚后）：

1. 脚本输出 `[3/3] 原始代码段缺失: 0 | patch 残留: 0`
2. 重启 Qoder，确认：优化输入按钮在 <3 字符/ >1000 字符时重新禁用
3. （可选）`node --check agents-window.desktop.main.js` 语法通过
4. （可选）Qoder 日志不再出现 `resolvePromptModelMeta` 相关调用

**注意事项**：

- 回滚**不影响专家团项目**（experts/ 的 P1-P6 patch 保留；如要一并还原，
  请用 experts/ 仓库的 `rollback_qoder_experts.bat`）
- **Qoder 升级会覆盖 patch**：升级后重跑 `patch_qoder_enhance.bat`
- **代理影响**：系统代理开启且代理不可用时，P-E 的 fetch 会失败并
  fallback 官方通道（`ERR_PROXY_CONNECTION_FAILED`）——无代理直连最稳
- **无上下文会话**：新 Quest（无上下文）点击优化输入，cosy 官方通道会拒绝
  （110/113）——P-E 本地通道不受此限（直接调用 DeepSeek，无需 Qoder 上下文）

## 目录结构

```
enhance/
├── patch_qoder_enhance.py/.bat     # 主 patch（P-A~P-E ×3，幂等，管理员）
├── rollback_qoder_enhance.py/.bat  # 精确逆向回滚
├── tools/                          # 逆向分析/验证辅助脚本
│   ├── extract_pe_*.py             # promptEnhance 代码定位
│   ├── extract_cosy_*.py           # cosy 二进制字符串/符号分析
│   ├── pe_*_test.py                # P-E stub 运行验证
│   ├── verify_enhance_*.py         # patch 目标/结果验证
│   └── check_enhance_*.py          # 日志通道验证
└── README.md
```

## 注意事项

- 本工具修改 Qoder 客户端文件（Program Files），仅适用于个人环境
- 所有修改自动备份，回滚脚本可精确逆向恢复
- P-E 直接使用你的 API key 调用第三方模型（api.deepseek.com），
  key 由 Qoder SecretStorage 管理，不落盘到本仓库
- 若 Qoder 升级重构 promptEnhance 逻辑，patch 可能失效——用 tools/ 重新定位

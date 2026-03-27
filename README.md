# AppleCalendar MCP Server（macOS 日历）

这是一个用于 macOS 日历（Calendar.app）的 MCP Server，支持日程的增删改查，并提供获取当前本地时间的工具，便于 AI 做时间规划。

## 已支持工具（Tools）

- `get_current_datetime`
  - 获取本机当前时间基准（年/月/日/时/分/秒）
  - 无参数
- `list_today_events`
  - 查询“今天”的日程（优先用于“今天有什么安排”）
  - 参数：`calendar_name`（可选，默认 `Calendar`）
- `list_calendar_events`
  - 按时间范围查询日程
  - 参数：`start_time`、`end_time`、`calendar_name`
  - 兼容说明：若不传 `start_time`/`end_time`，会默认查询“今天 00:00:00-23:59:59”
- `create_calendar_event`
  - 创建日程
  - 参数：`title`, `start_time`, `end_time`, `location`, `notes`, `calendar_name`
- `update_calendar_event`
  - 按 `event_uid` 修改日程
  - 参数：`event_uid`, `title`, `start_time`, `end_time`, `location`, `notes`, `calendar_name`
- `delete_calendar_event`
  - 按 `event_uid` 删除日程
  - 参数：`event_uid`, `calendar_name`

## 时间格式规范（Time Format）

- 推荐：`YYYY-MM-DD HH:MM`
- 兼容：`YYYY-MM-DD HH:MM:SS`
- 兼容：`YYYY-MM-DDTHH:MM` / `YYYY-MM-DDTHH:MM:SS`

## Cherry Studio 建议调用策略

为降低“首次工具调用报错但后续自动成功”的概率：

1. 先调用 `get_current_datetime` 获取当前时间基准
2. 用户问“今天行程/今天有什么安排”时优先调用 `list_today_events`
3. 需要范围查询时再调用 `list_calendar_events`
   - 若你显式传了 `start_time`，就必须同时传 `end_time`
4. 修改/删除前先 `list`（查到目标 `event_uid`），再调用 `update_calendar_event` / `delete_calendar_event`

## 配置（以 Cherry Studio 为例）

Cherry Studio 支持以 **STDIO** 方式接入本地 MCP Server（本项目即为 STDIO）。

### 方式 A：界面配置（推荐）

1. 打开 Cherry Studio 设置
2. 进入 `MCP Server`
3. 点击 `Add server`
4. 选择：
   - **Type**：`STDIO`
   - **Name**：例如 `mac-calendar`
   - **Command**：你要使用的 Python 解释器（必须是装了 `mcp` 的那个）
     - 常见：`python` / `python3` / `/Users/<you>/miniconda3/bin/python`
   - **Parameters / Args**：填入脚本路径
     - 例如：`/Users/at/项目s/47_AppleCalendar/server.py`
5. 保存后，在聊天框启用该 MCP server

### 方式 B：JSON 粘贴导入（如你的 Cherry Studio 支持）

在 `MCP Server` 的 JSON 配置处粘贴（把路径改成你的实际路径）：

```json
{
  "mcpServers": {
    "mac-calendar": {
      "command": "python",
      "args": ["/Users/at/项目s/47_AppleCalendar/server.py"]
    }
  }
}
```

如果你使用 Conda/venv，请把 `command` 改为对应解释器的**绝对路径**，确保 `import mcp` 能成功。

### macOS 权限提示

首次使用时，macOS 可能会弹窗询问“允许控制 日历/自动化”等权限：

- 若出现创建/查询失败，优先检查：
  - `系统设置 -> 隐私与安全性 -> 自动化`（给运行 Cherry Studio/MCP 的进程授权控制 Calendar）
  - 以及可能的 `日历` 权限项（不同 macOS 版本入口略有差异）

## 注意事项（Tips）

- `calendar_name` 若不存在，会自动回退到第一个日历。
- 若你的日历名称不是默认的 `"Calendar"`，可以改传你的实际日历名称（中文系统也可能叫“日历”或类似名称）。
- 更新与删除必须使用真实的 `event_uid`（建议先查询再操作）。




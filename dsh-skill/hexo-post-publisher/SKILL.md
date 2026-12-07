---
name: hexo-post-publisher
description: 当用户给出 URL 或一段文字并要求「发博客」时使用：成文、写入 hexo-posts 内容库、经人工审核后提交推送。
---

# 发布文章到 Hexo 内容库

内容库：`/home/ww/myCode/hexo-posts`（公开：https://github.com/1010n111/hexo-posts.git）
文章随后由 `1010n111/github-trending` 的每日流水线同步进博客并部署。

## 硬规则

- **未经用户明确同意，不得 `git add` / `git commit` / `git push`。**
- 只 stage 目标文件，禁止 `git add -A`。
- 审核不通过：删除草稿，不留下未跟踪文件。
- 内容库是公开的，不得写入草稿以外的隐私或密钥。

## 流程

1. 同步内容库：
   ```bash
   cd /home/ww/myCode/hexo-posts && git pull --rebase
   ```
2. 取素材：
   - 纯文字：直接使用。
   - URL：先用 `web_fetch` 抓正文。
   - `web_fetch` 被反爬重定向、返回 Cloudflare/人机校验页、内容明显是空壳或登录墙时，**改用侧边栏的 ego-browser 智能浏览器**，让用户亲手过验证：
     1. `ego_space_open({name: "default"})`（常驻 profile，登录态可复用）；
     2. `ego_navigate({url: "<原文链接>"})`；
     3. 先告诉用户「已在侧边栏打开，请在 ego lite 窗口里过一下验证」，再 `ego_wait_for_human({reason: "captcha", selector: "<正文容器选择器>"})` 阻塞等待。返回 `resolved: false` 只是还没弄完，不要当失败，说明情况后再调一次；
     4. 通过后用 `ego_js({expression: "document.body.innerText"})` 或 `ego_snapshot` 取正文，再按需 `ego_scroll` 翻页；
     5. 不要自己点验证码、不要替用户输账号密码；窗口不关，登录态留给下次。
3. 检索与核实（不可跳过）：在用户给的内容基础上，用 dsh 的搜索工具补充背景、版本、数据与对比，**每个事实都要有出处**。
   - `web_search`（多查询）/ `advanced_search`（要时间窗）/ `research`（要多源证据包）任选，视问题复杂度。
   - 官方文档、项目仓库、Release Notes、标准/规范优先；论坛、聚合站、SEO 农场、AI 摘要站不作唯一依据。
   - 关键数字、版本号、日期、API 行为，至少两个独立来源或官方来源确认；冲突时写明分歧，不擅自择一。
   - 查不到就写"未找到可靠来源"，不猜、不编。
4. 成文：中文技术博客语气；有标题、简短导语、正文。用户给的是素材和方向，不是文章全文——在此基础上扩展、补充背景与对比，但不得改变其结论。
5. 润色：加载 `humanizer-zh` skill（`/home/ww/.dsh/skills/humanizer-zh/SKILL.md`），按它的规则把全文过一遍——去掉空话、模板句、重复表达，让句子喘得过气。
   只改文字表达：事实、数字、版本号、链接、结论一个字都不能动；润色后逐条核对引用是否还在原位。
6. 生成元数据：
   ```bash
   python3.12 /home/ww/.dsh/skills/hexo-post-publisher/new_post.py --title "<标题>" [--slug <english-slug>]
   ```
   输出 JSON，取 `path`、`abbrlink`、`permalink`。中文标题建议同时给一个英文 `--slug`。
7. 写入 `<path>`（日期目录已由脚本给出），front-matter 见下。
8. **展示待审**：路径、front-matter、正文开头几行、本次引用的来源清单。等待用户明确同意。
9. 同意后：
   ```bash
   cd /home/ww/myCode/hexo-posts
   git add "<path>"
   git commit -m "post: YYYY-MM-DD <标题>"
   git push
   ```
10. 修订已发布文章：编辑同一文件，重复第 8-9 步，提交信息用 `post: update YYYY-MM-DD <标题>`。

## 引用规范

- 每条外部事实、数字、引述，正文中就近给出 Markdown 链接：`[来源名](https://...)`，不要只堆在文末。
- 文末固定加「## 参考」小节，逐条列出正文引用过的完整链接。
- 链接必须是真实抓取或搜索返回的 URL，禁止编造，禁止用搜索结果页代替目标页。
- 链接文字用站点名或页面标题，不写「点击这里」。
- 审核展示时，某处找不到出处就直接标出来，让用户决定删还是补。

## front-matter

```yaml
---
title: 文章标题
date: 'YYYY-MM-DD HH:MM:SS'
categories:
  - 技术笔记
tags:
  - 标签
author: ww
abbrlink: <脚本输出>
permalink: posts/<slug>/
---
```

- `date` 用北京时间。
- `categories` 按内容判断，拿不准用「技术笔记」。
- `permalink` 必须照抄脚本输出，别自己拼。用户文章放在 `_posts/user-content/<日期>/` 子目录里，
  不给 permalink 的话 Hexo 的 `posts/:title/` 会把目录带进 URL；显式写了才是干净的 `posts/<slug>/`。
- 文章地址 = `https://119291.xyz/posts/<slug>/`。

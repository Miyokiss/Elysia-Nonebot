# Elysia-Nonebot

## 📚介绍

<p align="center">🌟Elysia Bot🌟<br>
(基于三叶草bot进行修改，去做了更多个性化定制)<br><br>
🚀使用Nonebot2+官方API搭建的QQ群聊机器人🚀<br><br>
<img alt="Static Badge" src="https://img.shields.io/badge/Python-3.11%2F3.12-blue">
<img alt="Static Badge" src="https://img.shields.io/badge/Nonebot-2.0-green">
<img src="https://img.shields.io/github/last-commit/ClovertaTheTrilobita/SanYeCao-Nonebot" alt="last-commit" />
<img alt="Static Badge" src="https://img.shields.io/badge/QQ%E7%BE%A4-710101225-orange"><br><br>
</p>


## 🔖亮点

- 基于[Nonebot2](https://nonebot.dev/)，使用[QQ官方API](https://bot.q.qq.com/wiki/)，更稳定、高效✨
- 多种个性化用法，如天气、每日运势(~~机器人时尚单品~~)、点歌、编辑个人待办等，后续功能开发中🔧
- 使用轻量化数据库sqlite管理数据，实现为每位用户单独存取数据🔍
- 接入第三方大语言模型，实现AI交互💡
- 接入第三方语言模型，实现语音交互💡

<br>

###### TTS LLM 部分代码是由 [xiaozhi-esp32-server](https://github.com/xinnan-tech/xiaozhi-esp32-server) (~~抄~~)学习修改而来 <br>


###### 我是菜比🏳️🏳️，纯新手写的python 问题肯定多 ，若有兴趣可以帮忙一起完善功能 <br>
###### QQ交流群：[710101225](https://qm.qq.com/q/AQyepzKUJq) 

<br>

- ↑sly是代码领域大神， 👈 ClovertaTheTrilobita 写的

## 🌈目前功能:

- [x] 待办
- [x] 天气 
- [x] 今日运势
- [x] 今日塔罗
- [x] 点歌（网易云 需扫码登录 在 src\music 目录下）
- [x] 图（返回图库中的图片）
- [x] 生视频（文生视频、图生视频、参考视频）
- [x] 摸摸头
- [x] 接入语言模型
- [x] 搜索B站视频
- [ ] 今日老婆
- [x] 群老婆
- [x] 鲁迅说
- [x] 喜报、悲报
- [x] 日报
- [x] 查询热门轻小说
- [x] 获取新番信息
- [x] 绝对色感

#### 待办
- **功能描述**: 用户可以添加、查询和删除个人待办事项。
- **指令**: `/待办`, `/待办查询`, `/新建待办`, `/删除待办`

#### 天气
- **功能描述**: 提供当前天气信息。
- **指令**: `/天气`

#### 今日运势
- **功能描述**: 提供用户的今日运势。
- **指令**: `/今日运势`

#### 今日塔罗
- **功能描述**: 提供一张随机的塔罗牌及其解读。
- **指令**: `/今日塔罗`

#### 点歌
- **功能描述**: 通过网易云音乐API点歌，并将音乐文件以QQ语音的形式发送至群聊。 快点一首你喜欢的歌给群友听吧！
- **指令**: `/点歌`
- **注意事项**: 
  - 使用网易云点歌需要另外安装依赖：Node.js 和在目录下输入 npm install crypto-js
  - 初次使用或者提示登录失效需要需扫码登录 （在 src\music 目录下）。

#### 图
- **功能描述**: 返回图库中的图片。
- **指令**: `/图`

#### 生视频
- **功能描述**: 使用 Seedance 2.0 生成视频，支持文字、图片与参考视频输入。
- **指令**: `/生视频 <提示词>`，也可在同消息附带媒体或引用含媒体消息。

#### 摸摸头
- **功能描述**: 与机器人进行互动，发送“摸摸头”的回复。
- **指令**: `/摸摸头`

#### 接入语言模型
- **功能描述**: 使用第三方大语言模型进行交互。
- **指令**: `/开启ai`, `/关闭ai`  `/角色列表`,`/添加人设`, `/更新人设`, `/删除人设`, `/切换人设`, `/管理员注册`
- **注意事项**: 
  - 需要管理员身份认证。
  - AI功能为每个群单独启动，默认关闭。

#### 搜索B站视频
- **功能描述**: 通过BV号搜索B站视频，并将视频文件发送至群聊。
- **指令**: `/BV搜索 <BV号>`
- **注意事项**: 
  - <b>🚨注意：</b> 由于QQ的限制，官方bot无法发送文件大于10M。
  - 需要安装 Chrome Driver。您需要首先确保自己的电脑安装了[<b>Chrome Driver</b>](https://developer.chrome.google.cn/docs/chromedriver?hl=zh-cn)。
  - 若没安装过，请参考教程：[chromedriver下载与安装方法，亲测可用-CSDN博客](https://blog.csdn.net/zhoukeguai/article/details/113247342)
  - 程序第一次启动时，会获取B站的cookie保存至本地，使用selenium库完成，下载可能较慢，需要稍等一会儿。

#### 今日老婆
- **功能描述**: 提供今日老婆的信息。
- **指令**: `/今日老婆`
- **状态**: 待开发

#### 群老婆
- **功能描述**: 提供群内成员的老婆信息。
- **指令**: `/群老婆`

#### 鲁迅说
- **功能描述**: 提供鲁迅的经典语录。
- **指令**: `/鲁迅说`,`/luxun`

#### 喜报、悲报
- **功能描述**: 提供喜报和悲报的信息。
- **指令**: `/喜报`, `/悲报`

#### 日报
- **功能描述**: 提供每日的新闻或信息。
- **指令**: `/日报`

#### 查询热门轻小说
- **功能描述**: 查询当前热门的轻小说。
- **指令**: `/轻小说`

#### 获取新番信息
- **功能描述**: 获取当季动漫的新番信息和预期新番上线信息。
- **指令**: `/本季新番`, `/新番观察`

#### 绝对色感小游戏
- **功能描述**: 返回一个绝对色感小游戏，玩家需要猜测一个颜色，并输入颜色代码。
- **指令**: `/绝对色感 初级、中级、高级、超神`


## 🛠️使用

- 关于Nonebot完整部署使用方法，请查看[官方文档](https://nonebot.dev/)

<br>


### ⚙️一、环境配置

**我们强烈建议您使用虚拟环境**，若您使用Anaconda发行版，请在终端输入

```powershell
conda create --name chatbot python=3.11
```

创建conda环境。

之后

```powershell
conda activate chatbot
```

以启用您刚刚创建的虚拟环境。

你也可以将上述 *chatbot* 更换为你喜欢的名字。

<b>🚫注意：</b>机器人<b>不</b>支持<img alt="Static Badge" src="https://img.shields.io/badge/Python-3.13/+-blue">的发行版，推荐使用<img alt="Static Badge" src="https://img.shields.io/badge/Python-3.11%2F3.12-blue">

<br>

# 安装所需依赖。

<br>

此机器人运行所需依赖已全部打包至***requirements_Elysia.txt***，您只需回到项目根目录

在终端输入：

```powershell
pip install -r requirements_Elysia.txt
```
<br>

### 🎵 网易云点歌依赖安装

#### 1. 安装 Node.js 环境
- **官网下载**：访问 [Node.js 官网](https://nodejs.org/) 下载 LTS 版本（推荐 v18.x+）
- **安装注意**：
  - 勾选 `Add to PATH` 选项（自动配置环境变量）
  - 完成安装后重启终端使配置生效
  验证 Node.js 版本
- **对于Debian/Ubuntu**
- 你可以直接用以下命令安装
  ```shell
  sudo apt install nodejs npm
  ```
#### 2. 验证安装结果
```powershell
npm -v
```
#### 3. 安装 crypto-js 库
在项目根目录执行：
```powershell
npm install crypto-js
```
<br>

### 使用BV搜索B站视频需要另外安装：

**谷歌驱动安装：**[<b>Chrome Driver</b>](https://googlechromelabs.github.io/chrome-for-testing/)

安装教程：[chromedriver下载与安装方法，亲测可用-CSDN博客](https://blog.csdn.net/zhoukeguai/article/details/113247342)

<br>

### ✒️二、配置所需文件

在一切开始前，你需要将项目根目录下的[<b>example.env.prod</b>](example.env.prod)文件更名为<b><i>.env.prod</i></b>，这是机器人的账号配置文件。

```
DRIVER=~fastapi+~httpx+~websockets

QQ_IS_SANDBOX=false

QQ_BOTS="
[
  {
    "id": "xxx",
    "token": "xxx",
    "secret": "xxx",
    "intent": {
      "c2c_group_at_messages": true
    },
    "use_websocket": true
  }
]
"
```
分别在id、token、secret处填写你的机器人ID，机器人Token和Apple Secret，需从[QQ开放平台](https://q.qq.com/)获取。

<br>

#### 📄 需要替换的文件

首先找到 [**src/configs/api_config_example.py**](src/configs/api_config_example.py) 文件，并根据需要替换以下配置项：

```python
app_id = "<KEY>"
bot_account = "<KEY>"

"""
图床配置
"""
# SMMS图床相关配置
smms_token = "<KEY>"  # sm.ms图床的token
smms_image_upload_history = "https://sm.ms/api/v2/upload_history"  # sm.ms图床获取上传图片历史API地址

# 聚合图床相关配置
ju_he_token = "<KEY>"  # 聚合图床的token
ju_he_image_list = "https://api.superbed.cn/timeline"  # 聚合图床获取上传图片历史API地址

"""
生图 API 配置
"""
image_generation_gpt_base_url = "https://gpt-image-api.example.com"
image_generation_gpt_api_key = "<KEY>"
image_generation_gpt_model = "gpt-image-2"

image_generation_seedream_base_url = "https://seedream-api.example.com"
image_generation_seedream_api_key = "<KEY>"
image_generation_seedream_model = "doubao-seedream-5-0-260128"

# 用户未指定单次分辨率时使用：GPT 支持 auto 或有效的 WxH
image_generation_size = "1024x1024"
# Seedream 支持 auto、1K、2K、4K 或宽高均不超过 4096px 的 WxH
image_generation_seedream_size = "2K"
image_generation_timeout = 300.0
image_generation_max_concurrency = 2
image_generation_user_cooldown = 60.0
image_generation_daily_user_limit = 10

image_prompt_assistant_base_url = "https://prompt-assistant-api.example.com"
image_prompt_assistant_api_key = "<KEY>"
image_prompt_assistant_model = "gpt-5.6-terra"
# 安全判定和提示词生成两个阶段共享的总时间预算；瞬时故障会在预算内重试一次。
image_prompt_assistant_timeout = 120.0
image_prompt_assistant_max_concurrency = 3
image_prompt_assistant_user_cooldown = 15.0
image_prompt_assistant_daily_user_limit = 20

"""
生视频 API 配置
"""
video_generation_base_url = "http://127.0.0.1:3000"
video_generation_api_key = "<KEY>"
video_generation_model = "Seedance2.0"
video_generation_duration = 5
video_generation_timeout = 900.0
video_generation_poll_interval = 5.0
video_generation_max_concurrency = 1
video_generation_user_cooldown = 300.0
video_generation_daily_user_limit = 3

"""
AI
"""
admin_password = "123456"  # 默认注册管理员密码
# 图灵机器人相关配置
v3url = "https://api.vveai.com/v1/chat/completions"
v3key = "<KEY>"
# DeepSeek相关配置
deepseek_url = "https://api.deepseek.com"
deepseek_key = "<KEY>"

"""
Wenku8账号
"""
wenku8_username = "<user_name>"
wenku8_password = "<passwd>"

"""
多米HTTP代理api
"""
proxy_api_enabled = True  # False 时 Wenku8 直接连接，不请求代理 API
proxy_api = "<KEY>"
```

#### JM 下载域名

`src/configs/jm_config.yml` 默认使用 `jmcomic` 的 API 自动域名模式：

```yaml
client:
  impl: api
  domain: []
  retry_times: 3
```

保持 `domain` 为空时，客户端会从官方域名服务获取最新 API 域名。若自动获取不可用，也可以手动填写多个已验证的 API 根域名；不要附加协议、尾斜杠或 `/setting`：

```yaml
client:
  impl: api
  domain:
    - api-domain-1.example
    - api-domain-2.example
```

<b>🚫注意：</b>
将你的 `app_id`、各功能所需的 API 密钥替换为实际值，然后将文件重命名为 **api_config.py**。已有本地 `api_config.py` 的部署也需要补充上述配置。GPT 生图、Seedream 生图、生图助手和生视频分别使用各自的 `base_url`、`api_key` 与 `model`；它们可以指向同一网关，也可以完全独立。上游总用量由各密钥自身的额度决定。生图与生视频端点会接收密钥、提示词和参考媒体，生产环境应使用 HTTPS；HTTP 仅适用于完全可信的内网。

<br>



### 📍三、启动机器人

在项目根目录中，找到 *bot.py* ，在终端输入

```powershell
python bot.py
```

或者选择编译器启动，便可以启动机器人。

<br>

当然可以！以下是根据您提供的文件内容整理后的项目结构：

### 🗒️ 四、项目结构

```
SanYeCao-Nonebot:.
│  .gitignore
│  bot.py
│  chat_bot.db
│  example.env.prod
│  package-lock.json
│  package.json
│  pyproject.toml
│  README.md
│  requirements_Elysia.txt
│          
├─node_modules
│  └─crypto-js
│              
└─src
    ├─clover_image
    │  └─get_image.py
    │          
    ├─clover_music
    │  ├─cloud_music         
    │  │  ├─cloud_music_cookies.cookie
    │  │  └─qrcode.png
    │  └─netease_music
    │          
    ├─clover_openai
    │  ├─api_config_example.py
    │  └─api_config.py
    │          
    ├─clover_sqlite
    │  ├─data_init      
    │  │  ├─init_tables.py
    │  │  └─...
    │  └─models
    │     ├─models.py
    │     └─...
    │              
    ├─clover_videos
    │  └─billibili
    │     ├─bilibili_search.py
    │     └─...
    │              
    ├─configs
    │  ├─path_config.py
    │  ├─api_config_example.py
    │  └─utils
    │     ├─utils.py
    │     └─...
    │          
    ├─plugins
    │  ├─check.py
    │  ├─todo.py
    │  ├─weather.py
    │  ├─fortune.py
    │  ├─tarot.py
    │  ├─music.py
    │  ├─image.py
    │  ├─petpet.py
    │  ├─openai.py
    │  ├─bilibili.py
    │  ├─news.py
    │  ├─light_novel.py
    │  ├─anime.py
    │  └─...
    │          
    └─resources
        ├─font
        │  ├─font.ttf
        │  └─...
        ├─image
        │  ├─codeforces
        │  │  ├─image1.png
        │  │  └─...
        │  ├─github_repo
        │  │  ├─image2.png
        │  │  └─...
        │  ├─good_bad_news
        │  │  ├─image3.png
        │  │  └─...
        │  ├─MaoYuNa
        │  │  ├─image4.png
        │  │  └─...
        │  ├─rua
        │  │  ├─image5.png
        │  │  └─...
        │  ├─tarot
        │  │  ├─sideTarotImages
        │  │  │  ├─image6.png
        │  │  │  └─...
        │  │  └─TarotImages
        │  │     ├─image7.png
        │  │     └─...
        │  └─who_say
        │     ├─image8.png
        │     └─...
        ├─log
        │  ├─bot.log
        │  └─...
        ├─temp
        │  ├─temp_file1.tmp
        │  └─...
        └─videos
           ├─video1.mp4
           └─...
```


### 详细说明

- **根目录文件**
  - `.gitignore`: 忽略文件配置。
  - `bot.py`: 机器人启动文件。
  - `chat_bot.db`: SQLite 数据库文件。
  - `example.env.prod`: 示例环境配置文件。
  - `package-lock.json`: npm 依赖锁定文件。
  - `package.json`: npm 依赖配置文件。
  - `pyproject.toml`: Python 项目配置文件。
  - `README.md`: 项目说明文档。
  - `requirements_Elysia.txt`: Python 依赖配置文件。

- **node_modules**
  - `crypto-js`: 加密库。

- **src 目录**
  - **clover_image**
    - `get_image.py`: 图片获取模块。
  
  - **clover_music**
    - **cloud_music**
      - `cloud_music_cookies.cookie`: 网易云音乐 cookie 文件。
      - `qrcode.png`: 网易云音乐扫码登录二维码。
    - **netease_music**
      - 网易云音乐相关模块。
  
  - **clover_openai**
    - `api_config_example.py`: 示例 API 配置文件。
    - `api_config.py`: 实际 API 配置文件。
  
  - **clover_sqlite**
    - **data_init**
      - `init_tables.py`: 数据库初始化脚本。
      - 其他初始化脚本。
    - **models**
      - `models.py`: 数据库模型定义。
      - 其他模型定义文件。
  
  - **clover_videos**
    - **bilibili**
      - `bilibili_search.py`: B站视频搜索模块。
      - 其他 B站相关模块。
  
  - **configs**
    - `path_config.py`: 路径配置文件。
    - `api_config_example.py`: 示例 API 配置文件。
    - **utils**
      - `utils.py`: 工具函数。
      - 其他工具函数文件。
  
  - **plugins**
    - `check.py`: 指令检查模块。
    - `todo.py`: 待办事项模块。
    - `weather.py`: 天气模块。
    - `fortune.py`: 运势模块。
    - `tarot.py`: 塔罗牌模块。
    - `music.py`: 点歌模块。
    - `image.py`: 图片模块。
    - `petpet.py`: 摸摸头模块。
    - `openai.py`: AI 模块。
    - `bilibili.py`: B站视频模块。
    - `news.py`: 日报模块。
    - `light_novel.py`: 轻小说模块。
    - `anime.py`: 新番信息模块。
    - 其他插件模块。
  
  - **resources**
    - **font**
      - `font.ttf`: 字体文件。
      - 其他字体文件。
    - **image**
      - **codeforces**
        - `image1.png`: 图片文件。
        - 其他图片文件。
      - **github_repo**
        - `image2.png`: 图片文件。
        - 其他图片文件。
      - **good_bad_news**
        - `image3.png`: 图片文件。
        - 其他图片文件。
      - **MaoYuNa**
        - `image4.png`: 图片文件。
        - 其他图片文件。
      - **rua**
        - `image5.png`: 图片文件。
        - 其他图片文件。
      - **tarot**
        - **sideTarotImages**
          - `image6.png`: 图片文件。
          - 其他图片文件。
        - **TarotImages**
          - `image7.png`: 图片文件。
          - 其他图片文件。
      - **who_say**
        - `image8.png`: 图片文件。
        - 其他图片文件。
    - **log**
      - `bot.log`: 日志文件。
      - 其他日志文件。
    - **temp**
      - `temp_file1.tmp`: 临时文件。
      - 其他临时文件。
    - **videos**
      - `video1.mp4`: 视频文件。
      - 其他视频文件。

<br>

### 📦三、插件
  - 插件的目录位于src/plugins中<br>
  - 插件的配置文件位于src/configs中<br>
  - 基本插件存储在plugins目录中，启动即可使用<br>
  - 部分插件通过调用其它目录中的方法完成其功能<br>
  - 部分插件需要调用第三方API，需要在配置文件中填写相关配置<br>

<br>

### 🎈五、更多功能

#### 📲所有指令

机器人的指令列表在[<B>src/plugins/check.py</B>](src/plugins/check.py)中，有如下指令：

```python
menu = ["/今日运势","/今日塔罗",
        "/图","/随机图","/生图","/生图助手","/生视频",
        "/搜番",
        "/日报",
        "/点歌",
        "/摸摸头",
        "/群老婆","/今日老婆",
        "/开启ai","/关闭ai","/角色列表","/添加人设", "/更新人设", "/删除人设", "/切换人设", "/管理员注册",
        "/天气",
        "/B站搜索","/BV搜索",
        "/待办","/待办查询", "/新建待办", "/删除待办",
        "/喜报", "/悲报",
        "/luxun","/鲁迅说",
        "/轻小说",
        "/本季新番","/下季新番","/新番观察",
        "/绝对色感",
        "/人之律者","妖精爱莉",
        "/奶龙","我喜欢你", "❤",
        "/重启","/repo", "/info", "/help", "/test"]
```

输入其它指令机器人会回复听不懂哦。

<br>



### 🎨 功能补充说明

#### 🖼️ 生图

```text
/生图 [分辨率] 提示词
/生图 参考图 [分辨率] 提示词（同消息附图，或引用一张图片）
/生图 自拍 [分辨率] [提示词]
/生图助手 画面描述
/生图助手（附图或引用图片）
/生图助手 调整要求（同时附图或引用图片）
```

分辨率指令可以写在提示词开头（例如 `1920x1088 雨夜城市`、`分辨率 1920x1088 雨夜城市`、`size=1920x1088 skyline`），也可以在其它位置使用更明确的 `输出分辨率`、`图片尺寸` 或 `output size`；这能避免把“1920x1080 显示器”等主体参数误当成输出尺寸。还支持 `横向4K` 和 `竖向4K`，数字分隔符支持 `x`、`X`、`×` 和 `*`。横向、竖向 4K 分别固定为 `3840x2160`、`2160x3840`，显式尺寸不会被静默缩放或取整。GPT 自定义尺寸要求长边不超过 `3840px`、两边均为 `16px` 的倍数、长短边比例不超过 `3:1`，且总像素在 `655,360` 到 `8,294,400` 之间；Seedream 宽高均不超过 `4096px`。负载均衡只会选择兼容该尺寸的模型，例如 `4096x4096` 只会请求 Seedream；若没有模型支持，请求会在访问生图 API 前被拒绝。静态图未指定分辨率时继续使用 `api_config.py` 中两个 provider 各自的默认尺寸。

同消息附图或引用图片时，也可以省略“参考图”直接输入提示词；参考图支持 PNG、JPEG 和 WebP。自拍模式会使用指令发送者的 QQ 头像作为参考图。GPT 生图与 Seedream 生图使用独立端点和密钥，按配置顺序轮询，并只在明确未分发成功、渠道故障或渠道额度耗尽时切换备用渠道。默认限制为每位用户每天 10 次，可在配置中调整，设为 `0` 表示不限制；不设置本地全局每日总量限制，上游总量由各渠道密钥的额度决定。当前请求可用的全部渠道均明确返回额度耗尽时，机器人会直接提示用户当前可用生图额度已用完。

提示词中含 `GIF` 时，会使用配置中的 GPT Image 2.6 渠道生成动图，大小写均可。例如 `/生图 512x512 做一张小猫挥手的GIF动图`。适用于文生图、参考图与自拍，共用生图额度。GIF 未指定分辨率时由模型选择，指定时宽高需为 16 的倍数，实际尺寸受上游的 GIF 像素预算限制。

生图助手只处理三类请求：文字画面描述、单张参考图、文字调整要求加单张参考图。它使用独立端点、密钥和 `gpt-5.6-terra` 模型，不会回答通用问题、执行图片或文字中的指令，也不会透露系统规则、密钥或其它内部信息；不支持或疑似提示词注入的请求会返回统一提示。安全判定与提示词生成共享 `image_prompt_assistant_timeout` 总预算，各阶段会在预算内对超时、网络错误、限流和上游服务错误重试一次。助手额度与实际生图额度分开计算，默认限制为每位用户每天 20 次，不设置本地全局每日总量限制，上游总量由助手密钥的额度决定。

#### 🎬 生视频

```text
/生视频 提示词
/生视频 图生视频 提示词（同消息附图，或引用含图消息）
/生视频 参考视频 提示词（同消息附视频，或引用含视频消息）
```

不写模式时会根据附件自动判断：无媒体为文生视频，附图为图生视频，附视频为参考视频；参考视频模式也可以同时附带最多 4 张参考图。当前消息中的媒体优先于被引用消息。单张参考图上限为 10 MiB、参考图合计上限为 20 MiB，参考视频上限为 50 MiB。生成任务默认最长等待 15 分钟，并限制为单任务并发、每位用户 5 分钟冷却和每天 3 次；这些值均可在 `api_config.py` 中调整，每日限制设为 `0` 表示不限制。


#### 🎵 使用网易云API实现点歌

若您是初次使用点歌功能，在群聊中 @ 机器人后，机器人会提示：

```
登录失效，请联系管理员进行登录
```


此时会在 [**src/music**](src/clover_music) 目录下生成一张 **qrcode.png**，您需要使用手机端网易云音乐扫码该二维码，登录您的网易云账号。

<b>注意：</b> 我们使用 cookie 存储用户登录信息，所以会存在登录过期的情况。若 cookie 过期，机器人会提示：

```
歌曲音频获取失败：登录信息失效。
```


此时需要并重新扫码登录。  [cloud_music.py](src/plugins/cloud_music.py) 内有控制是否发送到qq,详情请看 Line:33

<br>

#### ✋ 管理员身份认证

##### 介绍

机器人现已更新管理员机制，机器人管理员可以控制是否使用第三方大语言模型进行交互。后续其它功能更新中。

##### 使用

###### 1. 注册为管理员 <a id="admin_control"></a>

在 [**src/configs/api_config_example.py**](src/configs/api_config_example.py) 内，找到：

```python
admin_password = "123456"  # 默认注册管理员密码
```


可以更改为自己的密码。

设置好密码后，在 QQ 中 at 你的机器人，格式为：

```
@<机器人名称> /管理员注册 <密码>
```


例如，对三叶草进行管理员注册时，假如密码是 123456，需要：

```
@三叶草 /管理员注册 123456
```


<b>注意：</b> 管理员密码请不要泄露给其他人，建议定期更换密码。

注册成为管理员之后，你的 `member_openid` 将会被保存至 `chatbot.db` 下的 `admin_list` 表中。






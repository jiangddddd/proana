# ProAna 微信小程序前端

## 使用方式

1. 打开微信开发者工具。
2. 选择“导入项目”，目录选择本文件夹 `miniprogram/`。
3. 本地调试时，在“详情 -> 本地设置”里勾选“不校验合法域名”。
4. 登录页的后端服务地址默认是：

```text
http://127.0.0.1:8000
```

如果手机真机预览，需要改成局域网或线上 HTTPS 地址。

## 页面结构

- `pages/login`：微信一键登录与服务地址配置
- `pages/home`：资产总览、今日管家建议、组合卡片
- `pages/portfolio`：组合切换、持仓明细、行业暴露
- `pages/report`：AI 日报详情
- `pages/risk`：风险中心与专项体检
- `pages/profile`：用户信息、偏好、登录逻辑说明

## 登录接口

小程序调用：

```http
POST /api/auth/wechat/login
```

后端返回现有 Bearer Token，后续接口统一使用：

```http
Authorization: Bearer <token>
```

## 预览模式

登录页点击“先预览前端界面”会进入本地预览数据，不依赖后端接口。

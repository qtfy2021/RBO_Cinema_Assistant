# Streamlit Community Cloud 部署说明

## 部署步骤

1. 打开 https://share.streamlit.io
2. 用 GitHub 账号登录（qtfy2021）
3. 填写部署信息：
   - Repository: `qtfy2021/RBO_Cinema_Assistant`
   - Branch: `main`
   - Main file path: `app.py`
4. 点击 Deploy

## 配置 API Key

部署后，在 Streamlit Cloud 的 Settings → Secrets 中添加：

```toml
ZHIPU_API_KEY = "你的智谱API密钥"
```

或者通过环境变量设置。无密钥时仍可使用 Explore a production 和 Find a screening 功能，但无法使用自由对话。

## 本地运行

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
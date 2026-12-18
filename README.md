# Shopify 珠宝主图 AI 换模特

把店铺产品主图中的模特统一换成同一个 AI 女模特(珠宝、构图、背景保持不变)。先本地生成、人工审核,再上传;原图备份且可回滚。

## 1. 准备
```bash
pip install -r requirements.txt
cp .env.example .env   # 填写密钥,.env 不会被提交
```

### 创建 Shopify 访问凭据
1. Shopify 后台 → Settings → Apps and sales channels → Develop apps → Create an app
2. Configure Admin API scopes:勾选 `read_products`、`write_products`(上传图片还需 `write_files` 可选)
3. Install app → 复制 **Admin API access token**(`shpat_...`,只显示一次)
4. `SHOPIFY_STORE` 填 `xxx.myshopify.com`

### 火山引擎 Seedream
开通"火山方舟",创建 API Key 填入 `ARK_API_KEY`,并在控制台开通模型 `doubao-seedream-4-0`。

## 2. 流程
```bash
python -m src.fetch                       # 拉取产品并备份原图到 data/original
python -m src.make_model --style "25-year-old East Asian woman, long black hair"
python -m src.make_model --pick 2         # 从 data/model/candidate_*.png 选定模特
python -m src.generate --limit 5          # 试跑 5 个
python -m src.review                      # 打开 http://localhost:8000 审核
python -m src.generate                    # 批量生成(被拒绝的会重做)
python -m src.publish                     # 干跑,查看将上传的内容
python -m src.publish --apply --limit 2   # 先上传 2 个验证
python -m src.publish --apply             # 全量上传
python -m src.rollback --id <产品ID>      # 回滚(或 --all)
```
上传后新图为主图,原图保留为次图。状态记录在 `data/manifest.json`,所有步骤可断点续跑。

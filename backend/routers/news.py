from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from crud import news
from config.db_config import get_db

# 创建 APIRouter 实例
router = APIRouter(prefix="/api/news", tags=["news"])

# 接口实现流程
# 1. 模块化路由 -> API 接口规范文档
# 2. 定义模型类 -> 数据库表 (数据库设计文档)
# 3. 在 crud 文件夹里创建文件, 封装操作数据库的方法
# 4. 在路由处理函数里面调用 crud 封装好的方法, 响应结果

@router.get("/categories")
async def get_categories(skip: int=0, limit: int=100, db: AsyncSession = Depends(get_db)):
    # 先获取数据库里面新闻分类数据 -> 先定义模型类 -> 封装查询数据的方法
    categories = await news.get_categories(db, skip, limit)
    return {
        "code": 200,
        "message": "success",
        "data": categories,
    }

@router.get("/list")
async def get_list(
    category_id: int = Query(..., alias="categoryId"),  # 这里 Query 的作用是？
    page: int = 1,
    page_size: int = Query(10, alias="pageSize", le=100),
    db: AsyncSession = Depends(get_db)
):  
    # 思路：处理分页规则 -> 查询新闻列表 -> 计算总量 -> 计算是否还有更多
    offset = (page - 1) * page_size
    news_list = await news.get_news_list(db, category_id, offset, page_size)
    total = await news.get_news_count(db, category_id)

    # 判断 hashMore: (跳过的 + 当前列表里面的数量) < 总量
    has_more = (offset + len(news_list)) < total
    return {
        "code": 200,
        "message": "获取新闻列表成功",
        "data": {
            "list": news_list,
            "total": total,
            "hasMore": has_more,    # T/F
        }
    }


@router.get("/detail")
async def read_news_detail(
    news_id: int = Query(..., alias="id"), 
    db: AsyncSession = Depends(get_db)
):
    # 获取新闻详情
    news_detail = await news.get_news_detail(db, news_id)
    if not news_detail:
        raise HTTPException(status_code=404, detail="新闻不存在")
    
    # 浏览量加一
    views_res = await news.increase_news_views(db, news_detail.id)      # news_id 相同
    if not views_res:
        raise HTTPException(status_code=404, detail="新闻不存在")
    
    # 相关新闻
    related_news = await news.get_related_news(db, news_detail.id, news_detail.category_id, limit=5)

    return {
        "code": 200,
        "message": "success",
        "data": {
            "id": news_detail.id,
            "title": news_detail.title,
            "content": news_detail.content,
            "image": news_detail.image,
            "author": news_detail.author,
            "publishTime": news_detail.publish_time,
            "categoryId": news_detail.category_id,
            "view": news_detail.views,
            "relatedNews": related_news,
        }
    }

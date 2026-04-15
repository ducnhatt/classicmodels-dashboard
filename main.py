from fastapi import FastAPI, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy import create_engine, Column, Integer, String, Date, Float, ForeignKey, func, text
from sqlalchemy.orm import declarative_base, relationship, sessionmaker, Session
import pandas as pd
from typing import Optional
import os

# ============================================================
# 1. KẾT NỐI CSDL
# ============================================================
DATABASE_URL = "mysql+pymysql://myuser:mypassword@localhost:3306/classicmodels"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ============================================================
# 2. ORM MODELS
# ============================================================
class Customer(Base):
    __tablename__ = 'customers'
    customerNumber = Column(Integer, primary_key=True)
    customerName   = Column(String(50))
    country        = Column(String(50))
    city           = Column(String(50))
    orders         = relationship("Order", back_populates="customer")

class Order(Base):
    __tablename__ = 'orders'
    orderNumber    = Column(Integer, primary_key=True)
    orderDate      = Column(Date)
    status         = Column(String(15))
    customerNumber = Column(Integer, ForeignKey('customers.customerNumber'))
    customer       = relationship("Customer", back_populates="orders")
    details        = relationship("OrderDetail", back_populates="order")

class OrderDetail(Base):
    __tablename__ = 'orderdetails'
    orderNumber      = Column(Integer, ForeignKey('orders.orderNumber'), primary_key=True)
    productCode      = Column(String(15), ForeignKey('products.productCode'), primary_key=True)
    quantityOrdered  = Column(Integer)
    priceEach        = Column(Float)
    order            = relationship("Order", back_populates="details")
    product          = relationship("Product", back_populates="details")

class Product(Base):
    __tablename__ = 'products'
    productCode      = Column(String(15), primary_key=True)
    productName      = Column(String(70))
    productLine      = Column(String(50))
    buyPrice         = Column(Float)
    MSRP             = Column(Float)
    details          = relationship("OrderDetail", back_populates="product")

# ============================================================
# 3. KHỞI TẠO FASTAPI
# ============================================================
app = FastAPI(title="ClassicModels Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Phục vụ file tĩnh (index.html)
app.mount("/static", StaticFiles(directory="."), name="static")

@app.get("/", response_class=FileResponse)
def root():
    return FileResponse("index.html")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ============================================================
# 4. API TÌM KIẾM
# ============================================================

# 4a. Tìm kiếm khách hàng
@app.get("/api/search/customers")
def search_customers(
    q: Optional[str] = Query(None, description="Tên khách hàng cần tìm"),
    country: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(Customer)
    if q:
        query = query.filter(Customer.customerName.ilike(f"%{q}%"))
    if country:
        query = query.filter(Customer.country == country)
    results = query.limit(50).all()
    return [
        {"customerNumber": c.customerNumber, "customerName": c.customerName,
         "country": c.country, "city": c.city}
        for c in results
    ]

# 4b. Tìm kiếm sản phẩm
@app.get("/api/search/products")
def search_products(
    q: Optional[str] = Query(None, description="Tên sản phẩm cần tìm"),
    productLine: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(Product)
    if q:
        query = query.filter(Product.productName.ilike(f"%{q}%"))
    if productLine:
        query = query.filter(Product.productLine == productLine)
    results = query.limit(50).all()
    return [
        {"productCode": p.productCode, "productName": p.productName,
         "productLine": p.productLine, "MSRP": p.MSRP}
        for p in results
    ]

# 4c. Tìm kiếm đơn hàng theo khoảng thời gian
@app.get("/api/search/orders")
def search_orders(
    from_date: Optional[str] = Query(None, description="Từ ngày (YYYY-MM-DD)"),
    to_date: Optional[str]   = Query(None, description="Đến ngày (YYYY-MM-DD)"),
    status: Optional[str]    = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(Order, Customer).join(Customer)
    if from_date:
        query = query.filter(Order.orderDate >= from_date)
    if to_date:
        query = query.filter(Order.orderDate <= to_date)
    if status:
        query = query.filter(Order.status == status)
    results = query.limit(100).all()
    return [
        {"orderNumber": o.orderNumber, "orderDate": str(o.orderDate),
         "status": o.status, "customerName": c.customerName}
        for o, c in results
    ]

# ============================================================
# 5. API THỐNG KÊ (PIVOT)
# ============================================================

# 5a. Doanh thu theo khách hàng (Top N) - dùng pivot + chart
@app.get("/api/stats/revenue-by-customer")
def revenue_by_customer(top: int = Query(10), db: Session = Depends(get_db)):
    sql = text("""
        SELECT c.customerName,
               ROUND(SUM(od.quantityOrdered * od.priceEach), 2) AS revenue
        FROM customers c
        JOIN orders o ON c.customerNumber = o.customerNumber
        JOIN orderdetails od ON o.orderNumber = od.orderNumber
        GROUP BY c.customerName
        ORDER BY revenue DESC
        LIMIT :top
    """)
    rows = db.execute(sql, {"top": top}).fetchall()
    return {"labels": [r[0] for r in rows], "data": [float(r[1]) for r in rows]}

# 5b. Doanh thu theo tháng (chart + pivot)
@app.get("/api/stats/revenue-by-month")
def revenue_by_month(db: Session = Depends(get_db)):
    sql = text("""
        SELECT DATE_FORMAT(o.orderDate, '%Y-%m') AS month_year,
               ROUND(SUM(od.quantityOrdered * od.priceEach), 2) AS revenue
        FROM orders o
        JOIN orderdetails od ON o.orderNumber = od.orderNumber
        GROUP BY month_year
        ORDER BY month_year
    """)
    rows = db.execute(sql).fetchall()
    return {"labels": [r[0] for r in rows], "data": [float(r[1]) for r in rows]}

# 5c. Doanh thu theo mặt hàng (Top N)
@app.get("/api/stats/revenue-by-product")
def revenue_by_product(top: int = Query(10), db: Session = Depends(get_db)):
    sql = text("""
        SELECT p.productName,
               ROUND(SUM(od.quantityOrdered * od.priceEach), 2) AS revenue
        FROM products p
        JOIN orderdetails od ON p.productCode = od.productCode
        GROUP BY p.productName
        ORDER BY revenue DESC
        LIMIT :top
    """)
    rows = db.execute(sql, {"top": top}).fetchall()
    return {"labels": [r[0] for r in rows], "data": [float(r[1]) for r in rows]}

# 5d. PIVOT: doanh thu theo khách hàng x tháng (Top 5 KH)
@app.get("/api/stats/pivot-customer-month")
def pivot_customer_month(db: Session = Depends(get_db)):
    sql = text("""
        SELECT c.customerName,
               DATE_FORMAT(o.orderDate, '%Y-%m') AS month_year,
               ROUND(SUM(od.quantityOrdered * od.priceEach), 2) AS revenue
        FROM customers c
        JOIN orders o ON c.customerNumber = o.customerNumber
        JOIN orderdetails od ON o.orderNumber = od.orderNumber
        GROUP BY c.customerName, month_year
        ORDER BY revenue DESC
    """)
    df = pd.read_sql(sql, engine)
    if df.empty:
        return {"labels": [], "datasets": []}

    # Lấy top 5 khách hàng theo tổng doanh thu
    top5 = df.groupby('customerName')['revenue'].sum().nlargest(5).index.tolist()
    df = df[df['customerName'].isin(top5)]

    pivot_df = pd.pivot_table(
        df, values='revenue', index='customerName',
        columns='month_year', aggfunc='sum', fill_value=0
    )

    colors = ["#6366f1","#f59e0b","#10b981","#ef4444","#3b82f6"]
    return {
        "labels": pivot_df.columns.tolist(),
        "datasets": [
            {"label": customer, "data": pivot_df.loc[customer].tolist(),
             "borderColor": colors[i % 5], "backgroundColor": colors[i % 5] + "33"}
            for i, customer in enumerate(pivot_df.index)
        ]
    }

# 5e. Danh sách quốc gia (filter)
@app.get("/api/meta/countries")
def get_countries(db: Session = Depends(get_db)):
    rows = db.query(Customer.country).distinct().order_by(Customer.country).all()
    return [r[0] for r in rows]

# 5f. Danh sách product lines (filter)
@app.get("/api/meta/product-lines")
def get_product_lines(db: Session = Depends(get_db)):
    rows = db.query(Product.productLine).distinct().order_by(Product.productLine).all()
    return [r[0] for r in rows]
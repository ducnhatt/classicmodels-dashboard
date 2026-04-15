# ClassicModels Dashboard

Website thống kê và tìm kiếm doanh thu trên CSDL **ClassicModels**, sử dụng FastAPI + SQLAlchemy ORM + RESTful API + Chart.js.

## Tính năng

- 📊 Thống kê doanh thu theo **khách hàng**, **thời gian**, **mặt hàng**
- 🔄 **Pivot table** doanh thu Top 5 khách hàng theo tháng
- 📈 Biểu đồ Bar/Line Chart trực quan
- 🔍 Tìm kiếm khách hàng, sản phẩm, đơn hàng
- 🗄️ ORM với SQLAlchemy, MySQL chạy qua Docker

## Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Backend | FastAPI + SQLAlchemy (ORM) |
| Database | MySQL 8.0 (Docker) |
| Frontend | HTML + CSS + Chart.js |
| API | RESTful API |

## Screenshots

![Tổng quan Dashboard](demo/1.png)
![Thống kê theo khách hàng](demo/2.png)
![Thống kê theo thời gian](demo/3.png)
![Thống kê theo mặt hàng](demo/4.png)
![Tìm kiếm tổng hợp](demo/5.png)

## Cách chạy

### Yêu cầu
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- Python 3.10+

### Bước 1 — Chuẩn bị dữ liệu

Tải file SQL tại: https://www.mysqltutorial.org/getting-started-with-mysql/mysql-sample-database/

Đặt file `mysqlsampledatabase.sql` vào thư mục `init-scripts/`:
```
init-scripts/
└── mysqlsampledatabase.sql
```

### Bước 2 — Khởi động MySQL
```bash
docker compose up -d
```

Kiểm tra dữ liệu đã nạp (chờ ~30 giây):
```bash
docker exec classicmodels-mysql mysql -umyuser -pmypassword classicmodels -e "SHOW TABLES;"
```

### Bước 3 — Cài thư viện Python
```bash
pip install -r requirements.txt
```

### Bước 4 — Chạy server
```bash
uvicorn main:app --reload --port 8000
```

### Bước 5 — Mở website
Truy cập: http://localhost:8000

API Docs (Swagger): http://localhost:8000/docs

## Cấu trúc project

```
DB_Progamming/
├── main.py                  # FastAPI backend + ORM models + API
├── index.html               # Frontend dashboard
├── requirements.txt         # Python dependencies
├── docker-compose.yml       # Cấu hình Docker MySQL
└── init-scripts/
    └── mysqlsampledatabase.sql  # (không upload lên git)
```

## API Endpoints

| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/api/search/customers` | Tìm kiếm khách hàng |
| GET | `/api/search/products` | Tìm kiếm sản phẩm |
| GET | `/api/search/orders` | Tìm kiếm đơn hàng theo thời gian |
| GET | `/api/stats/revenue-by-customer` | Doanh thu theo khách hàng |
| GET | `/api/stats/revenue-by-month` | Doanh thu theo tháng |
| GET | `/api/stats/revenue-by-product` | Doanh thu theo sản phẩm |
| GET | `/api/stats/pivot-customer-month` | Pivot: KH × Tháng |

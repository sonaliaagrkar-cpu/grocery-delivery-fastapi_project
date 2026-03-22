from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()

# -------------------- Q1 --------------------
@app.get("/")
def home():
    return {"message": "Welcome to FreshMart Grocery"}

# -------------------- Q2 --------------------
items = [
    {"id": 1, "name": "Tomato", "price": 40, "unit": "kg", "category": "Vegetable", "in_stock": True},
    {"id": 2, "name": "Milk", "price": 60, "unit": "litre", "category": "Dairy", "in_stock": True},
    {"id": 3, "name": "Apple", "price": 120, "unit": "kg", "category": "Fruit", "in_stock": False},
    {"id": 4, "name": "Rice", "price": 70, "unit": "kg", "category": "Grain", "in_stock": True},
    {"id": 5, "name": "Eggs", "price": 80, "unit": "dozen", "category": "Dairy", "in_stock": True},
    {"id": 6, "name": "Potato", "price": 30, "unit": "kg", "category": "Vegetable", "in_stock": True}
]

@app.get("/items")
def get_items():
    return {
        "items": items,
        "total": len(items),
        "in_stock_count": sum(1 for i in items if i["in_stock"])
    }

# -------------------- SUMMARY --------------------
@app.get("/items/summary")
def summary():
    return {
        "total": len(items),
        "in_stock": sum(1 for i in items if i["in_stock"]),
        "out_of_stock": sum(1 for i in items if not i["in_stock"]),
        "categories": list(set(i["category"] for i in items))
    }

# -------------------- SEARCH (ABOVE ID) --------------------
@app.get("/items/search")
def search(keyword: str):
    result = [
        i for i in items
        if keyword.lower() in i["name"].lower()
        or keyword.lower() in i["category"].lower()
    ]
    return {"results": result, "total_found": len(result)}

# -------------------- SORT --------------------
@app.get("/items/sort")
def sort_items():
    sorted_items = sorted(items, key=lambda x: x["price"])
    return {"items": sorted_items, "sorted_by": "price"}

# -------------------- PAGINATION --------------------
@app.get("/items/page")
def paginate(page: int = 1, limit: int = 3):
    start = (page - 1) * limit
    end = start + limit
    total_pages = (len(items) + limit - 1) // limit

    return {
        "page": page,
        "total_pages": total_pages,
        "items": items[start:end]
    }

# -------------------- FILTER --------------------
@app.get("/items/filter")
def filter_items(category: str = None, max_price: int = None, in_stock: bool = None):
    result = items

    if category is not None:
        result = [i for i in result if i["category"] == category]

    if max_price is not None:
        result = [i for i in result if i["price"] <= max_price]

    if in_stock is not None:
        result = [i for i in result if i["in_stock"] == in_stock]

    return {"items": result}

# -------------------- GET BY ID (ALWAYS BELOW) --------------------
@app.get("/items/{item_id}")
def get_item(item_id: int):
    for i in items:
        if i["id"] == item_id:
            return i
    return {"error": "Item not found"}

# -------------------- ORDERS --------------------
orders = []
order_counter = 1

@app.get("/orders")
def get_orders():
    return {"orders": orders, "total": len(orders)}

# -------------------- ORDER MODEL --------------------
class OrderRequest(BaseModel):
    customer_name: str = Field(..., min_length=2)
    item_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0, le=50)
    delivery_address: str = Field(..., min_length=10)
    delivery_slot: str = "Morning"
    bulk_order: bool = False

# -------------------- HELPERS --------------------
def find_item(item_id):
    for i in items:
        if i["id"] == item_id:
            return i
    return None

def calculate_total(price, quantity, slot, bulk):
    total = price * quantity

    if bulk and quantity >= 10:
        total *= 0.92

    if slot == "Morning":
        total += 40
    elif slot == "Evening":
        total += 60

    return total

# -------------------- CREATE ORDER --------------------
@app.post("/orders")
def create_order(order: OrderRequest):
    global order_counter

    item = find_item(order.item_id)
    if not item:
        return {"error": "Item not found"}

    if not item["in_stock"]:
        return {"error": "Out of stock"}

    total = calculate_total(item["price"], order.quantity, order.delivery_slot, order.bulk_order)

    new_order = {
        "order_id": order_counter,
        "customer": order.customer_name,
        "item": item["name"],
        "quantity": order.quantity,
        "total_cost": total,
        "status": "confirmed"
    }

    orders.append(new_order)
    order_counter += 1

    return new_order

# -------------------- ADD ITEM --------------------
class NewItem(BaseModel):
    name: str
    price: int
    unit: str
    category: str
    in_stock: bool = True

@app.post("/items")
def add_item(item: NewItem):
    for i in items:
        if i["name"].lower() == item.name.lower():
            return {"error": "Duplicate item"}

    new_item = item.dict()
    new_item["id"] = len(items) + 1
    items.append(new_item)
    return new_item

# -------------------- UPDATE --------------------
@app.put("/items/{item_id}")
def update_item(item_id: int, price: int = None, in_stock: bool = None):
    item = find_item(item_id)
    if not item:
        return {"error": "Not found"}

    if price is not None:
        item["price"] = price
    if in_stock is not None:
        item["in_stock"] = in_stock

    return item

# -------------------- DELETE --------------------
@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    item = find_item(item_id)
    if not item:
        return {"error": "Not found"}

    items.remove(item)
    return {"message": "Deleted"}

# -------------------- CART --------------------
cart = []

@app.post("/cart/add")
def add_cart(item_id: int, quantity: int = 1):
    item = find_item(item_id)
    if not item or not item["in_stock"]:
        return {"error": "Not available"}

    for c in cart:
        if c["item_id"] == item_id:
            c["quantity"] += quantity
            return {"msg": "Updated cart"}

    cart.append({"item_id": item_id, "quantity": quantity})
    return {"msg": "Added to cart"}

@app.get("/cart")
def get_cart():
    total = 0
    for c in cart:
        item = find_item(c["item_id"])
        total += item["price"] * c["quantity"]
    return {"cart": cart, "total": total}

@app.delete("/cart/{item_id}")
def remove_cart(item_id: int):
    for c in cart:
        if c["item_id"] == item_id:
            cart.remove(c)
            return {"msg": "Removed"}
    return {"error": "Not found"}

# -------------------- CHECKOUT --------------------
class Checkout(BaseModel):
    customer_name: str
    delivery_address: str
    delivery_slot: str

@app.post("/cart/checkout")
def checkout(data: Checkout):
    if not cart:
        return {"error": "Cart empty"}

    global order_counter
    result = []
    total = 0

    for c in cart:
        item = find_item(c["item_id"])
        cost = item["price"] * c["quantity"]
        total += cost

        result.append({
            "order_id": order_counter,
            "item": item["name"],
            "quantity": c["quantity"]
        })
        order_counter += 1

    cart.clear()
    return {"orders": result, "total": total}

# -------------------- ORDERS SEARCH --------------------
@app.get("/orders/search")
def search_orders(name: str):
    return {"results": [o for o in orders if name.lower() in o["customer"].lower()]}

# -------------------- BROWSE --------------------
@app.get("/items/browse")
def browse(keyword: str = None):
    result = items
    if keyword:
        result = [i for i in result if keyword.lower() in i["name"].lower()]
    return {"items": result}
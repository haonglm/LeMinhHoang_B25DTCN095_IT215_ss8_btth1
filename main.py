from fastapi import FastAPI, HTTPException, status, Query
from pydantic import BaseModel, Field
from typing import Optional, List

app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

# CÁC SCHEMAS

# Thùng chứa dữ liệu gửi lên khi tạo Carrier
class CarrierCreate(BaseModel):
    code: str
    name: str = Field(..., min_length=3) # tên tối thiểu 3 ký tự
    max_weight_capacity: int = Field(..., gt=0) # Tải trọng phải lớn hơn 0
    status: str

# Thùng chứa dữ liệu trả về của Carrier
class CarrierResponse(BaseModel):
    id: int
    code: str
    name: str
    max_weight_capacity: int
    status: str

# Thùng chứa dữ liệu gửi lên khi tạo Shipment
class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0) # Trọng lượng phải lớn hơn 0
    dispatch_date: str 
    shift: str 

# Thùng chứa dữ liệu trả về của Shipment
class ShipmentResponse(BaseModel):
    id: int
    carrier_id: int
    order_reference: str
    total_weight: int
    dispatch_date: str
    shift: str

# CÁC API QUẢN LÝ ĐỐI TÁC VẬN CHUYỂN (CARRIERS)
# Thêm mới đối tác
@app.post("/carriers", response_model=CarrierResponse, status_code=status.HTTP_201_CREATED)
def create_carrier(carrier_in: CarrierCreate):
    # Kiểm tra status nhập vào có hợp lệ không
    valid_statuses = ["ACTIVE", "INACTIVE", "SUSPENDED"]
    if carrier_in.status.upper() not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trạng thái status phải thuộc: ACTIVE, INACTIVE, SUSPENDED"
        )
        
    # Chặn bẫy dữ liệu trùng code 
    for code in carriers:
        if code["code"].upper() == carrier_in.code.upper():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mã code của đơn vị vận chuyển đã tồn tại trên hệ thống"
            )
            
    # Tạo object mới và gán ID tự tăng
    new_id = len(carriers) + 1 if carriers else 1
    new_carrier = {
        "id": new_id,
        "code": carrier_in.code.upper(),
        "name": carrier_in.name,
        "max_weight_capacity": carrier_in.max_weight_capacity,
        "status": carrier_in.status.upper()
    }
    carriers.append(new_carrier)
    return new_carrier

# Lấy danh sách đối tác
@app.get("/carriers", response_model=List[CarrierResponse], status_code=status.HTTP_200_OK)
def get_carriers(
    keyword: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    min_weight: Optional[int] = None
):
    results = []
    
    for carrier in carriers:
        # Lọc theo từ khóa keyword thêm lower để đồng bộ
        if keyword:
            kw_lower = keyword.lower()
            if kw_lower not in carrier["name"].lower() and kw_lower not in carrier["code"].lower():
                continue # Nếu không khớp thì bỏ qua phần tử này và chuyển sang phần tử tiếp theo
                
        # Lọc theo trạng thái hoạt động
        if status_filter:
            if carrier["status"].upper() != status_filter.upper():
                continue
                
        # Lọc theo năng lực vận chuyển tối thiểu
        if min_weight:
            if carrier["max_weight_capacity"] < min_weight:
                continue
                
        # thêm vào danh sách kết quả
        results.append(carrier)
        
    return results

# Lấy một đối tác
@app.get("/carriers/{carrier_id}", response_model=CarrierResponse, status_code=status.HTTP_200_OK)
def get_carrier_detail(carrier_id: int):
    for carrier in carriers:
        if carrier["id"] == carrier_id:
            return carrier
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrier not found")

# Cập nhật thông tin đối tác
@app.put("/carriers/{carrier_id}", response_model=CarrierResponse, status_code=status.HTTP_200_OK)
def update_carrier(carrier_id: int, carrier_in: CarrierCreate):
    # Validate trạng thái hợp lệ
    valid_statuses = ["ACTIVE", "INACTIVE", "SUSPENDED"]
    if carrier_in.status.upper() not in valid_statuses:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Trạng thái không hợp lệ")

    for carrier in carriers:
        if carrier["id"] == carrier_id:
            # Kiểm tra xem code mới sửa có bị trùng với người khác hay không
            for other in carriers:
                if other["id"] != carrier_id and other["code"].upper() == carrier_in.code.upper():
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Mã code mới bị trùng lặp")
            
            # Tiến hành cập nhật giá trị mới
            carrier["code"] = carrier_in.code.upper()
            carrier["name"] = carrier_in.name
            carrier["max_weight_capacity"] = carrier_in.max_weight_capacity
            carrier["status"] = carrier_in.status.upper()
            return carrier
            
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrier not found")

# Xóa đối tác 
@app.delete("/carriers/{carrier_id}", status_code=status.HTTP_200_OK)
def delete_carrier(carrier_id: int):
    for i in range(len(carriers)):
        if carriers[i]["id"] == carrier_id:
            carriers.pop(i) 
            return {"message": "Xóa đối tác thành công!"}
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrier not found")


# CÁC API QUẢN LÝ CHUYẾN GIAO HÀNG (SHIPMENTS)
# tạo chuyến giao hàng mới
@app.post("/shipments", response_model=ShipmentResponse, status_code=status.HTTP_201_CREATED)
def create_shipment(shipment_in: ShipmentCreate):
    # Kiểm tra ca làm việc gửi lên có nằm trong quy chuẩn không
    valid_shifts = ["MORNING", "AFTERNOON", "NIGHT"]
    if shipment_in.shift.upper() not in valid_shifts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Ca làm việc (shift) chỉ được nhận: MORNING, AFTERNOON, NIGHT"
        )

    # Kiểm tra carrier_id truyền lên có tồn tại trong hệ thống không
    selected_carrier = None
    for carrier in carriers:
        if carrier["id"] == shipment_in.carrier_id:
            selected_carrier = carrier
            break
            
    if selected_carrier is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Đối tác vận chuyển chỉ định không tồn tại")
        
    # Kiểm tra đối tác được chọn phải có trạng thái hoạt động là ACTIVE
    if selected_carrier["status"] != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Không thể gán đơn. Đối tác hiện đang ở trạng thái: {selected_carrier['status']}"
        )
        
    # Kiểm tra khối lượng chuyến hàng xem xe có chở được không
    if shipment_in.total_weight > selected_carrier["max_weight_capacity"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Sự cố quá tải! Trọng lượng hàng ({shipment_in.total_weight}kg) vượt giới hạn xe ({selected_carrier['max_weight_capacity']}kg)"
        )
        
    # Kiểm tra trùng lịch điều phối 
    for shipment in shipments:
        if (shipment["carrier_id"] == shipment_in.carrier_id and 
            shipment["dispatch_date"] == shipment_in.dispatch_date and 
            shipment["shift"].upper() == shipment_in.shift.upper()):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Đối tác này đã được xếp lịch vận chuyển trong ca làm việc này của ngày hôm nay!"
            )
            
    # thêm vào
    new_shipment_id = len(shipments) + 1 if shipments else 1
    new_shipment = {
        "id": new_shipment_id,
        "carrier_id": shipment_in.carrier_id,
        "order_reference": shipment_in.order_reference,
        "total_weight": shipment_in.total_weight,
        "dispatch_date": shipment_in.dispatch_date,
        "shift": shipment_in.shift.upper()
    }
    shipments.append(new_shipment)
    return new_shipment

# Xem toàn bộ danh sách các chuyến giao hàng
@app.get("/shipments", response_model=List[ShipmentResponse], status_code=status.HTTP_200_OK)
def get_all_shipments():
    return shipments
Phần 1: Báo cáo lỗi logic
Lỗi 1: Thêm sinh viên vào lớp không tồn tại
Dữ liệu test (Request Body):

JSON
{
    "student_code": "SV003",
    "full_name": "Nguyễn Văn C",
    "class_id": 999
}
Kết quả thực tế: Hệ thống vẫn trả về 201 Created và thêm sinh viên thành công với class_id: 999.

Kết quả mong đợi: Hệ thống phải trả về lỗi 404 Not Found với thông báo "Lớp học không tồn tại".

Nguyên nhân lỗi: Thiếu điều kiện kiểm tra biến classroom sau khi tìm kiếm. Nếu classroom là None, code vẫn tiếp tục chạy xuống dưới mà không bị chặn lại.

Đoạn code cần sửa:

Python
if not classroom:
    raise HTTPException(
        status_code=404,
        detail="Lớp học không tồn tại"
    )
Lỗi 2: Sai điều kiện kiểm tra số lượng tối đa của lớp học (Lớp đã đủ vẫn thêm được)
Dữ liệu test (Request Body): Thêm sinh viên vào lớp có id: 1 (Lớp này đang có 2 sinh viên, max_students là 2):

JSON
{
    "student_code": "SV003",
    "full_name": "Nguyễn Văn C",
    "class_id": 1
}
Kết quả thực tế: Hệ thống vẫn trả về 201 Created và tăng tổng số sinh viên trong lớp lên 3.

Kết quả mong đợi: Hệ thống phải trả về lỗi 400 Bad Request với thông báo "Lớp học đã đủ số lượng".

Nguyên nhân lỗi: Sử dụng sai dấu so sánh toán học: if classroom and len(current_students) > classroom["max_students"]:. Khi số lượng hiện tại bằng số lượng tối đa (2 > 2 là False), điều kiện này bị bỏ qua và vẫn cho phép thêm sinh viên thứ 3 vào lớp.

Đoạn code cần sửa: Thay đổi dấu > thành >=.

Lỗi 3: Kiểm tra trùng mã sinh viên bị sai phạm vi (Chỉ kiểm tra trong cùng một lớp)
Dữ liệu test (Request Body): Thêm sinh viên có mã trùng với sinh viên lớp khác (ví dụ: tạo sinh viên mới ở lớp id: 2 nhưng dùng lại mã "SV001" của lớp 1):

JSON
{
    "student_code": "SV001",
    "full_name": "Lê Hoàng Long",
    "class_id": 2
}
Kết quả thực tế: Hệ thống trả về 201 Created thành công, dẫn đến việc hệ thống tồn tại 2 sinh viên khác nhau có chung mã "SV001".

Kết quả mong đợi: Hệ thống phải trả về lỗi 409 Conflict với thông báo "Mã sinh viên đã tồn tại".

Nguyên nhân lỗi: Đoạn code kiểm tra trùng lặp đang sử dụng toán tử and bắt trùng cả mã sinh viên VÀ mã lớp: if student["student_code"] == student_data.student_code and student["class_id"] == student_data.class_id. Điều này khiến hệ thống hiểu rằng "chỉ tính là trùng nếu trùng mã sinh viên trong cùng một lớp", vi phạm quy tắc nghiệp vụ là mã sinh viên không được trùng trong toàn hệ thống.

Đoạn code cần sửa: Bỏ điều kiện kiểm tra class_id khi dò mã trùng.

# code đã sửa



from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

app = FastAPI()

class StudentCreate(BaseModel):
    student_code: str
    full_name: str
    class_id: int

classrooms = [
    {
        "id": 1,
        "name": "FastAPI Basic",
        "max_students": 2,
        "status": "OPEN"
    },
    {
        "id": 2,
        "name": "Python Foundation",
        "max_students": 3,
        "status": "CLOSED"
    }
]

students = [
    {
        "id": 1,
        "student_code": "SV001",
        "full_name": "Nguyễn Văn An",
        "class_id": 1
    },
    {
        "id": 2,
        "student_code": "SV002",
        "full_name": "Trần Minh Bình",
        "class_id": 1
    }
]

@app.get("/classrooms")
def get_classrooms():
    return classrooms

@app.get("/students")
def get_students():
    return students

@app.post(
    "/students",
    status_code=status.HTTP_201_CREATED
)
def create_student(student_data: StudentCreate):
    classroom = next(
        (
            classroom
            for classroom in classrooms
            if classroom["id"] == student_data.class_id
        ),
        None
    )

    if not classroom:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lớp học không tồn tại"
        )

    if classroom["status"] == "CLOSED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lớp học đã đóng"
        )

    current_students = [
        student
        for student in students
        if student["class_id"] == student_data.class_id
    ]

    if len(current_students) >= classroom["max_students"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lớp học đã đủ số lượng"
        )

    duplicated_student = next(
        (
            student
            for student in students
            if student["student_code"] == student_data.student_code
        ),
        None
    )

    if duplicated_student:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Mã sinh viên đã tồn tại"
        )

    new_student = {
        "id": len(students) + 1,
        "student_code": student_data.student_code,
        "full_name": student_data.full_name,
        "class_id": student_data.class_id
    }

    students.append(new_student)
    return new_student

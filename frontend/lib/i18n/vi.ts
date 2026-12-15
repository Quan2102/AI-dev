export const vi = {
  "app.name": "StudyFlow AI",
  "app.demo": "Bản demo: tài khoản và AI được mô phỏng. Đừng tải lên tài liệu riêng tư.",
  "app.skip": "Đến nội dung chính",

  "landing.title": "Học từ chính tài liệu của bạn, câu trả lời nào cũng có nguồn",
  "landing.lead":
    "Tải bài giảng lên, hỏi bằng tiếng Việt, làm bài kiểm tra ngắn. StudyFlow chỉ ra chủ đề bạn còn yếu và đoạn cần đọc lại.",
  "landing.start": "Tạo tài khoản",
  "landing.login": "Đăng nhập",
  "landing.example": "Ví dụ về một câu trả lời. Chọn số trong ngoặc để xem nguồn.",
  "landing.q": "Vì sao RSA an toàn?",
  "landing.a":
    "Độ an toàn của RSA dựa trên độ khó của bài toán phân tích một số nguyên lớn thành hai thừa số nguyên tố [1]. Khóa công khai gồm n và e, còn khóa bí mật d được giữ kín [2].",
  "landing.doc": "Bài giảng mật mã học",
  "landing.quote1": "Bài toán phân tích n = p × q được cho là khó khi p và q đủ lớn.",
  "landing.quote2": "Khóa công khai là cặp (n, e). Khóa bí mật d chỉ người nhận biết.",
  "landing.stepsTitle": "Một vòng học",
  "landing.step1": "Tải tài liệu lên",
  "landing.step1Text": "PDF có lớp chữ, DOCX hoặc TXT, tối đa 5 MB.",
  "landing.step2": "Hỏi và tóm tắt",
  "landing.step2Text": "Mỗi ý dẫn về đúng trang hoặc mục. Tài liệu không có thì StudyFlow nói là không có.",
  "landing.step3": "Tự kiểm tra",
  "landing.step3Text": "5 đến 10 câu theo chủ đề, có giải thích và nguồn sau khi nộp.",
  "landing.step4": "Ôn đúng chỗ yếu",
  "landing.step4Text": "Điểm theo chủ đề là chỉ dấu tham khảo, dựa trên các câu bạn đã làm.",
  "landing.limits":
    "Bản thử nghiệm học thuật. Chỉ dùng tài liệu công khai hoặc không nhạy cảm.",

  "source.heading": "Nguồn",
  "source.number": "Nguồn {number}",
  "source.page": "trang {page}",
  "source.pages": "trang {start}–{end}",
  "source.section": "mục {section}",

  "notFound.title": "Không tìm thấy trang này",
  "notFound.text": "Liên kết có thể đã cũ hoặc bị gõ sai.",
  "notFound.home": "Về trang chủ",
} as const;

export type MessageKey = keyof typeof vi;

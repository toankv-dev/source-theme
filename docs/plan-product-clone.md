# Plan: skill `product-clone`

Spec: [SPEC-product-clone.md](SPEC-product-clone.md) (đã duyệt 2026-11-28). Việc chi tiết:
[todo-product-clone.md](todo-product-clone.md). Trạng thái: **chờ duyệt plan.**

## Tổng quan

Một skill của repo (`.claude/skills/product-clone/`) gồm các lệnh Python + Playwright. Mỗi lệnh làm một bước của spec
và in ra một JSON ngắn. Phần "nghĩ" (đọc dữ liệu đối thủ, chuẩn hoá, xếp loại kiểu bán, chia description, điền
document) là các hàm thuần, test bằng pytest không cần mạng. Phần "làm" (tải trang, đăng nhập, gọi API admin, kiểm
storefront) nằm trong vài file IO. Claude chỉ đọc tóm tắt và `survey.md`, viết đúng một file nhỏ (`sections.json`).

## Đồ thị phụ thuộc

```
Spike API (T1) ─────────────────────────────┐ (xác nhận endpoint + payload → references/admin-api.md)
                                            │
Khung + .env (T2) ─┬─ Adapter Selless (T3) ─┼─ fetch_product (T4) ── Adapter Shopify / generic (T5)
                   │                        │
                   ├─ Session + guard (T6) ─┼─ create (T8) ── publish + add-to-store (T9)
                   │                        │       ▲
                   └─ describe (T7) ────────┴───────┘
                                                    │
Xếp loại kiểu bán (T10) ── survey (T11) ── điền section (T12) ── page + publish-page (T13) ── verify (T14)
                                                                                                  │
                                                         SKILL.md + tài liệu (T15) ── nghiệm thu staging (T16)
```

## Quyết định kiến trúc

1. **Một skill tự đủ.** Code nằm trong `.claude/skills/product-clone/scripts/`. Mẫu `Session` / guard / đăng nhập
   **copy và chỉnh** từ `shopdy-skills/store-page-from-link/scripts/_common.py`, không import: skill kia được cài sang
   repo shopdy-promax, hai bên không dùng chung đường dẫn.
2. **Ghi vào admin bằng `fetch` trong trang đã đăng nhập** (`Session.api`: token `adlux:auth` trong localStorage +
   `x-workspace-id`), riêng upload file dùng `context.request` với cùng header. Mọi request `/api/**` đi qua một
   **guard** có danh sách cho phép theo job: chỉ các endpoint của luồng, chỉ id sản phẩm / listing của job (đọc từ
   `state.json`), chặn mọi `DELETE`, discount, Publish to system, và mọi host không phải môi trường của job.
3. **Lõi thuần, IO mỏng.** `normalize.py`, `describe.py`, `styles.py`, `sections.py` không gọi mạng. `fetch_product.py`,
   `admin.py`, `survey.py`, `verify.py` chỉ nối IO với lõi. Test chạy được trên máy không có tài khoản.
4. **Chạy lại an toàn.** Mỗi lệnh đọc `state.json` của job. Bước đã xong thì bỏ qua (in "already done"). Job ghi lại
   môi trường lúc tạo; lệnh sau gọi khác môi trường thì dừng (exit 1).
5. **Môi trường.** `--env` mặc định `staging`. Mỗi môi trường có profile trình duyệt riêng
   (`downloads/product-clone/.profile-<env>/`). Thêm `local` (`SHOPDY_LOCAL_URL`, mặc định `http://localhost:5173`) chỉ
   để phát triển và test. Production chỉ khi lệnh có `--env production` (SKILL.md: chỉ khi người dùng yêu cầu rõ).
6. **Trang sản phẩm làm trên listing** (bản của store, `/api/theme-editor/listings/<listingId>/template`): publish ở đó
   là trang chạy trên đúng store đó, không đụng store khác. Template = **cùng template với sản phẩm mẫu** của store;
   block gói copy cấu hình của sản phẩm mẫu (tên gói, nhãn, gói nổi bật khớp discount của store). **Đã chốt sau
   spike T1:** template của sản phẩm mẫu = `pageTemplateHandle` của bản master của nó (`null` = `default`); áp bằng
   `POST …/listings/<id>/template/apply {handle}` (chỉ trang trên store này, không đổi `pageTemplateHandle`), rồi copy
   setting của block gói từ document của mẫu, điền section, `PUT …/draft`, `POST …/publish`. Store trống: template
   đầu tiên của theme mà `styles.classify` ra bundle. Chi tiết: `references/admin-api.md`.
7. **Media upload từ file đã tải về máy** (bước 1 của spec): ảnh qua `POST /api/media/upload`, video qua upload-sessions.
   Dự phòng nếu video không đi được đường đó: `upload-url-batch` (server shopdy tự tải về kho của nó; URL cuối vẫn là
   của shopdy). Không bao giờ gửi URL của đối thủ vào sản phẩm hay document.
8. **Không đổi code shopdy-promax.** Thiếu endpoint nào thì dừng, viết nháp ticket, hỏi mã Jira (quy tắc của repo).

## Danh sách việc

### Giai đoạn 0: Spike (rủi ro cao nhất, làm trước)
- [ ] T1: Spike API admin trên local stack → `references/admin-api.md`

### Checkpoint 0
- [ ] Mọi endpoint của luồng đã có request / response mẫu thật; 1050 variant qua được (hoặc biết giới hạn); đường
      upload video đã rõ; cách áp template đã chốt. **Xem lại với người dùng nếu có gì khác spec.**

### Giai đoạn 1: Lấy dữ liệu đối thủ
- [ ] T2: Khung skill, `.env.example`, `.gitignore`, chọn môi trường
- [ ] T3: Adapter Selless + chuẩn hoá (fixture daisybras)
- [ ] T4: `fetch_product.py`: nhận diện nguồn, tải mọi media, `product.json`
- [ ] T5: Adapter Shopify + generic (JSON-LD)

### Checkpoint A
- [ ] `fetch_product.py https://daisybras.com/` → 10/15/7, 1050 variant, 22 ảnh gallery + 4 ảnh + 3 video description
      trong `media/`; `pytest` xanh.

### Giai đoạn 2: Tạo sản phẩm trên admin
- [ ] T6: Session, đăng nhập bằng `.env`, guard, `admin.py login | stores`
- [ ] T7: `describe.py`: làm sạch description, thay link media
- [ ] T8: `admin.py create`: upload media, tạo sản phẩm draft, đọc lại kiểm
- [ ] T9: `admin.py publish | add-to-store`

### Checkpoint B
- [ ] Trên local: sản phẩm Daisy Bra active, 1050 variant có ảnh, description đủ, có trên `story-test.local`, 0 URL
      đối thủ; chạy lại không tạo trùng. `pytest` xanh.

### Giai đoạn 3: Trang sản phẩm
- [ ] T10: `styles.py`: xếp loại template / trang bundle-badge + chọn kiểu theo store
- [ ] T11: `survey.py` → `survey.md` + `survey.json`
- [ ] T12: `sections.py`: `sections.json` → document (Lunara)
- [ ] T13: `admin.py page | publish-page`
- [ ] T14: `verify.py`: storefront 360 / 1440

### Checkpoint C
- [ ] Chạy đủ luồng trên local rồi staging với daisybras: tiêu chí 2–9 của spec đạt. **Xem lại với người dùng.**

### Giai đoạn 4: Đóng gói skill
- [ ] T15: `SKILL.md`, `references/selling-styles.md`, cập nhật `CLAUDE.md`
- [ ] T16: Nghiệm thu trên staging + đo chi phí

### Checkpoint cuối
- [ ] Mọi tiêu chí của spec đạt (tiêu chí 1 đo bằng `transcript-cost.js`); spec chuyển sang "xong"; người dùng duyệt.

## Rủi ro

| Rủi ro | Mức | Cách xử lý |
|---|---|---|
| ~~`POST /api/products` với 1050 variant bị từ chối / chậm~~ | Đã hết | T1: 1050 variant trong 1 request, 2,4 s. Giới hạn body 1 MB ≈ 6000 variant: quá thì tạo theo lô |
| Upload video trên staging/production khác local (direct upload lên kho ngoài) | Cao | Local nhận mp4 qua `/products/media/upload` (`direct: false`); T16 thử lại trên staging; dự phòng upload-sessions rồi `upload-url-batch` |
| ~~Cách áp template cho listing chưa rõ~~ | Đã hết | T1: apply theo handle lên listing → draft → publish, đã thử đủ trên local |
| API local khởi động lại khi có người sửa code shopdy-promax (500 tạm thời qua proxy) | Thấp | Thử lại 1 lần trước khi coi 500 là lỗi thật |
| Form đăng nhập đổi / captcha | Trung bình | Không điền được thì mở cửa sổ cho người dùng tự đăng nhập (exit 4 kèm hướng dẫn) |
| Trang đối thủ bị bot check hoặc Selless đổi cấu trúc | Trung bình | Exit 2 / lỗi rõ ràng; adapter generic làm dự phòng, trường đoán thì hỏi trước khi tạo |
| Theme của store có block gói chưa có trong bảng | Thấp | Hỏi người dùng một lần, thêm vào `references/selling-styles.md` |
| Storefront chậm ngay sau publish (cold start, đã gặp 2026-11-24) | Thấp | `verify.py` thử lại tới 60 s trước khi báo lỗi |
| Staging URL / tài khoản chưa có trong `.env` | Thấp | `admin.py login` báo thiếu biến nào; người dùng tự điền |

## Song song được

- T3 và T6 / T7 (sau T2) độc lập nhau; T5 làm song song với giai đoạn 2; T10 và T12 là hàm thuần, làm được trước khi
  có T11.
- Không song song: T8 → T9 → T13 (cùng một sản phẩm, cùng `state.json`).

## Câu hỏi mở

Không có câu chặn việc. Cần người dùng: (1) local stack chạy được để làm T1 và Checkpoint B (admin `localhost:5173`, tài
khoản local điền vào `.env`); (2) điền `SHOPDY_STAGING_URL` + tài khoản trước Checkpoint C.

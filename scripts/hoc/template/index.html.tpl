<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}}</title>
<style>
{{CSS}}
</style>
</head>
<body>
<!--
HỢP ĐỒNG TEMPLATE: build.py thay 4 dấu trong cặp ngoặc nhọn kép: TITLE (tên trang, đã html.escape),
  CSS (nội dung style.css), JS (nội dung app.js), DATA_JSON (JSON theo design.md "Hợp đồng dữ liệu";
  phải thay "</" thành "<\/" trước khi nhúng).
Dấu hiệu trong lessons[].html (build.py sinh):
  chip trích dẫn  <a class="cite" href="#" data-cite="ID">nhãn</a>   (ID khoá của citations)
  mở md thư viện  <a href="#" data-doc="docs/x.md" data-anchor="slug">nhãn</a>
  ảnh nhúng       <figure><img src="assets/a.png" alt="" data-path="docs/a.png"><figcaption>chú thích</figcaption></figure>
  khối đọc code   <div class="doccode" data-cite="ID"></div>  (template tự vẽ từ citations[ID]:
                  kind "doccode", text = code nguyên văn, l1, l2, groups:[{l1,l2,what,why,example}])
  Tự kiểm         md thường, đáp án trong <details><summary>Đáp án</summary>...</details>
Trường dùng thêm: lessons[].html KHÔNG chứa tiêu đề h1 (template tự in lessons[].title);
  citations[ID].page (hoặc l1) = số trang PDF; library.{pdf,img,docx}[]: {path,title,href}.
-->
<noscript><p class="fatal">Trang cần JavaScript để hiển thị. Hãy bật JavaScript trong Chrome rồi mở lại.</p></noscript>
<div id="app" class="app">
  <header class="top">
    <button class="btn only-small" id="btn-nav" type="button" aria-label="Mở menu bài">☰</button>
    <div class="brand" id="brand"></div>
    <input id="q" class="search" type="search" placeholder="Tìm trong trang (không cần gõ dấu)" aria-label="Tìm kiếm toàn trang" autocomplete="off">
    <button class="btn" id="btn-panel" type="button" aria-label="Bật tắt panel trích dẫn">Trích dẫn</button>
  </header>
  <nav class="nav" id="nav" aria-label="Danh sách bài"></nav>
  <main class="main" id="main" tabindex="-1"></main>
  <aside class="panel" id="panel" aria-label="Trích dẫn"></aside>
</div>
<div class="backdrop" id="backdrop"></div>
<div class="lb" id="lb" hidden role="dialog" aria-label="Xem ảnh">
  <button class="btn lb-close" id="lb-close" type="button" aria-label="Đóng">✕</button>
  <div class="lb-box"><img id="lb-img" alt=""></div>
  <p class="lb-cap" id="lb-cap"></p>
</div>
<script id="data" type="application/json">{{DATA_JSON}}</script>
<script>
{{JS}}
</script>
</body>
</html>

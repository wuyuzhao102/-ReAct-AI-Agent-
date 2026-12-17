const NAV = [
  { key: "login",      icon: "🔐", label: "登录 / 注册", href: "01-登录页.html" },
  { key: "courseware", icon: "📚", label: "课件管理",   href: "02-课件管理页.html" },
  { key: "chat",       icon: "💬", label: "AI 对话",     href: "03-对话页.html" },
  { key: "archive",    icon: "🗂️", label: "学习档案",   href: "04-档案页.html" },
  { key: "graph",      icon: "🕸️", label: "知识图谱",   href: "05-知识图谱页.html" },
];

function renderSidebar(active) {
  return `
  <aside class="sidebar">
    <div class="logo">
      <div class="logo-mark">课</div>
      <div>
        <div class="logo-text">CourseMate</div>
        <div class="logo-sub">课程学习助手</div>
      </div>
    </div>
    <nav class="nav">
      <div class="nav-label">学习空间</div>
      ${NAV.map(n => `
        <a class="nav-item ${n.key === active ? "active" : ""}" href="${n.href}">
          <span class="nav-icon">${n.icon}</span><span>${n.label}</span>
        </a>`).join("")}
    </nav>
    <div class="nav-user">
      <div class="avatar">伍</div>
      <div>
        <div class="user-name">伍宇钊</div>
        <div class="user-role">软工 2402 · 学生</div>
      </div>
    </div>
  </aside>`;
}

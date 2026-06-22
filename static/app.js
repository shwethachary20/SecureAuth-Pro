// ─── Password Toggle ───────────────────────────────────────
function togglePwd(id) {
  const el = document.getElementById(id);
  const icon = document.getElementById(id + '-eye');
  if (!el || !icon) return;
  if (el.type === 'password') {
    el.type = 'text';
    icon.classList.replace('fa-eye', 'fa-eye-slash');
  } else {
    el.type = 'password';
    icon.classList.replace('fa-eye-slash', 'fa-eye');
  }
}

// ─── Password Strength ─────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Password strength meter
  const pw = document.getElementById('reg-password');
  if (pw) pw.addEventListener('input', updateStrength);

  // Scroll-spy: only runs on the landing page (sections with IDs)
  initScrollSpy();
});

// ─── Scroll-Spy ────────────────────────────────────────────
function initScrollSpy() {
  const sections = ['home', 'features', 'security', 'about', 'contact'];
  const navLinks = document.querySelectorAll('.nav-link[data-section]');
  if (!navLinks.length) return;

  // If not on index page, don't run observer
  const hasSections = sections.some(id => document.getElementById(id));
  if (!hasSections) return;

  function setActive(sectionId) {
    navLinks.forEach(link => {
      link.classList.toggle('active', link.dataset.section === sectionId);
    });
  }

  // IntersectionObserver watches each section; whichever is most visible wins
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        setActive(entry.target.id);
      }
    });
  }, {
    rootMargin: '-40% 0px -55% 0px', // trigger when section is ~40% from top
    threshold: 0
  });

  sections.forEach(id => {
    const el = document.getElementById(id);
    if (el) observer.observe(el);
  });

  // Also handle click: immediately set active on anchor click
  navLinks.forEach(link => {
    link.addEventListener('click', () => {
      const sec = link.dataset.section;
      if (sec) setActive(sec);
    });
  });
}

function updateStrength(e) {
  const pw = e.target.value;
  const bars = [document.getElementById('sb1'), document.getElementById('sb2'),
                document.getElementById('sb3'), document.getElementById('sb4')];
  const txt = document.getElementById('strength-text');
  if (!bars[0] || !txt) return;

  bars.forEach(b => { b.className = 's-bar'; });

  if (!pw.length) { txt.textContent = 'None'; txt.style.color = 'var(--text-muted)'; return; }

  let score = 0;
  if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) score++;
  if (/[0-9]/.test(pw)) score++;
  if (/[^A-Za-z0-9]/.test(pw)) score++;
  if (pw.length >= 8) score++;

  const levels = [
    { cls: 'weak',   label: 'Weak',   color: '#ef4444', count: 1 },
    { cls: 'fair',   label: 'Fair',   color: '#eab308', count: 2 },
    { cls: 'good',   label: 'Good',   color: '#3b82f6', count: 3 },
    { cls: 'strong', label: 'Strong', color: '#10b981', count: 4 },
  ];
  const lvl = levels[Math.min(score, 4) - 1] || levels[0];
  for (let i = 0; i < lvl.count; i++) bars[i].classList.add(lvl.cls);
  txt.textContent = lvl.label;
  txt.style.color = lvl.color;
}

// ─── Admin Charts ─────────────────────────────────────────
async function initAdminCharts() {
  if (!document.getElementById('activityChart')) return;
  try {
    const [sRes, aRes] = await Promise.all([fetch('/api/stats'), fetch('/api/activity')]);
    const stats = await sRes.json();
    const act = await aRes.json();

    document.getElementById('stat-total-users').textContent = stats.total_users;
    document.getElementById('stat-success-logins').textContent = stats.successful_logins;
    document.getElementById('stat-failed-logins').textContent = stats.failed_logins;

    const scoreEl = document.getElementById('stat-security-score');
    scoreEl.innerHTML = `${stats.security_score}<span style="font-size:16px;color:var(--text-muted);align-self:flex-end;margin-bottom:2px">/100</span>`;
    scoreEl.style.display = 'flex';
    scoreEl.style.alignItems = 'baseline';
    scoreEl.style.gap = '2px';

    Chart.defaults.font.family = "'Inter', sans-serif";
    Chart.defaults.color = '#6b7280';
    Chart.defaults.scale.grid.color = '#f1f5f9';

    // Line chart
    new Chart(document.getElementById('activityChart').getContext('2d'), {
      type: 'line',
      data: {
        labels: act.labels,
        datasets: [
          {
            label: 'Successful',
            data: act.success,
            borderColor: '#10b981',
            backgroundColor: 'rgba(16,185,129,0.08)',
            borderWidth: 2.5,
            tension: 0.4,
            fill: true,
            pointBackgroundColor: '#10b981',
            pointRadius: 4,
          },
          {
            label: 'Failed',
            data: act.failed,
            borderColor: '#ef4444',
            backgroundColor: 'rgba(239,68,68,0.06)',
            borderWidth: 2.5,
            tension: 0.4,
            fill: true,
            pointBackgroundColor: '#ef4444',
            pointRadius: 4,
          }
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: {
          legend: { position: 'top', labels: { boxWidth: 12, padding: 16 } },
          tooltip: {
            backgroundColor: 'white', titleColor: '#111827', bodyColor: '#6b7280',
            borderColor: '#e2e8f0', borderWidth: 1, padding: 12
          }
        },
        scales: { y: { beginAtZero: true, suggestedMax: 10 } }
      }
    });

    // Doughnut chart
    new Chart(document.getElementById('ratioChart').getContext('2d'), {
      type: 'doughnut',
      data: {
        labels: ['Success', 'Failed'],
        datasets: [{ data: [stats.successful_logins, stats.failed_logins],
          backgroundColor: ['#10b981', '#ef4444'], borderWidth: 0, hoverOffset: 6 }]
      },
      options: {
        responsive: true, maintainAspectRatio: false, cutout: '72%',
        plugins: { legend: { position: 'bottom', labels: { boxWidth: 12, padding: 16 } } }
      }
    });

  } catch (err) {
    console.error('Analytics error:', err);
  }
}

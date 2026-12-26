/**
 * ALTUM - Industrial AI & Fabric Inspection Engineering
 * Interactive Simulator, ROI Calculator, Modular Product Filter & Form Logic
 */

document.addEventListener('DOMContentLoaded', () => {
  initHeroSlider();
  initDashboardTabs();
  initProductFilter();
  initImageHoverZoom();
  initMobileNavigation();
  initContactForm();
  initScrollSpy();
});

/* ==========================================================================
   0. CORPORATE HERO SLIDER
   ========================================================================== */
function initHeroSlider() {
  const slides = document.querySelectorAll('.hero-slide');
  const dots = document.querySelectorAll('.hero-dot');
  const prevBtn = document.getElementById('hero-prev');
  const nextBtn = document.getElementById('hero-next');

  if (!slides.length) return;

  let current = 0;
  let timer;

  function showSlide(index) {
    current = (index + slides.length) % slides.length;
    slides.forEach((s, i) => s.classList.toggle('active', i === current));
    dots.forEach((d, i) => d.classList.toggle('active', i === current));
  }

  function resetTimer() {
    clearInterval(timer);
    timer = setInterval(() => showSlide(current + 1), 6500);
  }

  dots.forEach((dot, idx) => {
    dot.addEventListener('click', () => {
      showSlide(idx);
      resetTimer();
    });
  });

  if (prevBtn) {
    prevBtn.addEventListener('click', () => {
      showSlide(current - 1);
      resetTimer();
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener('click', () => {
      showSlide(current + 1);
      resetTimer();
    });
  }

  resetTimer();
}

/* ==========================================================================
   1B. CENTRALIZED QC DASHBOARD TABS
   ========================================================================== */
function initDashboardTabs() {
  const tabs = document.querySelectorAll('.dash-tab');
  const panels = document.querySelectorAll('.dash-panel');

  if (!tabs.length || !panels.length) return;

  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      const targetId = tab.getAttribute('data-tab');

      tabs.forEach(t => {
        t.classList.remove('active');
        t.setAttribute('aria-selected', 'false');
      });
      tab.classList.add('active');
      tab.setAttribute('aria-selected', 'true');

      panels.forEach(panel => {
        panel.classList.toggle('active', panel.id === targetId);
      });
    });
  });
}

/* ==========================================================================
   2. SCALABLE PRODUCT CATEGORY FILTER
   ========================================================================== */
function initProductFilter() {
  const filterButtons = document.querySelectorAll('.filter-btn');
  const productCards = document.querySelectorAll('.product-card');

  if (!filterButtons.length) return;

  filterButtons.forEach(button => {
    button.addEventListener('click', () => {
      filterButtons.forEach(b => {
        b.classList.remove('active');
        b.setAttribute('aria-selected', 'false');
      });
      button.classList.add('active');
      button.setAttribute('aria-selected', 'true');

      const filterValue = button.getAttribute('data-filter');

      productCards.forEach(card => {
        const category = card.getAttribute('data-category');
        if (filterValue === 'all' || category === filterValue) {
          card.style.display = 'flex';
          setTimeout(() => {
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
          }, 10);
        } else {
          card.style.opacity = '0';
          card.style.transform = 'translateY(10px)';
          setTimeout(() => {
            card.style.display = 'none';
          }, 200);
        }
      });
    });
  });
}

/* ==========================================================================
   3. MOBILE NAVIGATION
   ========================================================================== */
function initMobileNavigation() {
  const menuToggle = document.getElementById('menu-toggle');
  const mobileMenu = document.getElementById('mobile-menu');
  const mobileLinks = document.querySelectorAll('.mobile-nav-link, .mobile-cta');

  if (!menuToggle || !mobileMenu) return;

  menuToggle.addEventListener('click', () => {
    const isOpen = mobileMenu.classList.toggle('open');
    menuToggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    mobileMenu.setAttribute('aria-hidden', isOpen ? 'false' : 'true');
  });

  mobileLinks.forEach(link => {
    link.addEventListener('click', () => {
      mobileMenu.classList.remove('open');
      menuToggle.setAttribute('aria-expanded', 'false');
      mobileMenu.setAttribute('aria-hidden', 'true');
    });
  });
}

/* ==========================================================================
   5. CONTACT & DEMO REQUEST FORM
   ========================================================================== */
function initContactForm() {
  const form = document.getElementById('demo-form');
  const successBox = document.getElementById('form-success');
  const resetBtn = document.getElementById('reset-form-btn');
  const submitBtn = document.getElementById('submit-btn');

  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    // Basic validation
    const fullName = document.getElementById('fullName').value.trim();
    const phone = document.getElementById('phone').value.trim();
    const cityLocation = document.getElementById('cityLocation').value.trim();
    const machineCount = document.getElementById('machineCount').value.trim();
    const privacyConsent = document.getElementById('privacyConsent');

    if (!fullName || !phone || !cityLocation || !machineCount) {
      alert('Please fill in your name, mobile number, mill location, and number of circular machines.');
      return;
    }

    if (privacyConsent && !privacyConsent.checked) {
      alert('Please agree to the Privacy Notice before submitting.');
      return;
    }

    const originalBtnContent = submitBtn.innerHTML;
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span>Sending Request...</span>';

    try {
      const formData = new FormData(form);
      const response = await fetch('https://api.web3forms.com/submit', {
        method: 'POST',
        body: formData
      });
      const result = await response.json();

      if (response.ok && result.success) {
        form.style.display = 'none';
        successBox.style.display = 'block';
      } else {
        alert(result.message || 'Could not send request. Please try again or email prakash@altumtec.com.');
      }
    } catch (err) {
      alert('Network error while sending request. Please try again or call +91 96559 18908.');
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = originalBtnContent;
    }
  });

  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      form.reset();
      form.style.display = 'flex';
      successBox.style.display = 'none';
    });
  }
}

/* ==========================================================================
   6. SCROLL SPY & STICKY HEADER EFFECTS
   ========================================================================== */
function initScrollSpy() {
  const sections = document.querySelectorAll('section[id]');
  const navLinks = document.querySelectorAll('.nav-link');
  const header = document.getElementById('header');

  window.addEventListener('scroll', () => {
    const scrollY = window.pageYOffset;

    // Header shadow enhancement on scroll
    if (header) {
      if (scrollY > 40) {
        header.style.boxShadow = '0 4px 20px rgba(15, 23, 42, 0.08)';
      } else {
        header.style.boxShadow = 'none';
      }
    }

    // Active link highlighting
    sections.forEach(current => {
      const sectionHeight = current.offsetHeight;
      const sectionTop = current.offsetTop - 120;
      const sectionId = current.getAttribute('id');

      if (scrollY > sectionTop && scrollY <= sectionTop + sectionHeight) {
        navLinks.forEach(link => {
          link.classList.remove('active');
          if (link.getAttribute('href') === `#${sectionId}`) {
            link.classList.add('active');
          }
        });
      }
    });
  });
}

/* ==========================================================================
   7. HOVER ENLARGE LIGHTBOX FOR DEFECTS, QC DASHBOARD & IDLE LOG
   ========================================================================== */
function initImageHoverZoom() {
  const overlay = document.getElementById('image-zoom-overlay');
  const zoomBox = document.getElementById('image-zoom-box');
  const zoomImg = document.getElementById('image-zoom-img');
  const zoomCaption = document.getElementById('image-zoom-caption');
  const closeBtn = document.getElementById('image-zoom-close');
  const targets = document.querySelectorAll('.capture-img-wrap, .dash-window-img');

  if (!overlay || !zoomBox || !zoomImg || !targets.length) return;

  let hoverTimer = null;

  function openZoom(container) {
    const img = container.querySelector('img');
    if (!img || !img.getAttribute('src')) return;

    let captionText = img.getAttribute('alt') || '';
    const card = container.closest('.corp-capture-card, .dash-window-card');
    if (card) {
      const titleEl = card.querySelector('h4, h3');
      if (titleEl) captionText = titleEl.textContent.trim();
    }

    zoomImg.src = img.getAttribute('src');
    zoomImg.alt = img.getAttribute('alt') || captionText;
    if (zoomCaption) zoomCaption.textContent = captionText;

    overlay.classList.add('open');
    overlay.setAttribute('aria-hidden', 'false');
  }

  function closeZoom() {
    clearTimeout(hoverTimer);
    overlay.classList.remove('open');
    overlay.setAttribute('aria-hidden', 'true');
  }

  targets.forEach(target => {
    target.addEventListener('mouseenter', () => {
      clearTimeout(hoverTimer);
      hoverTimer = setTimeout(() => openZoom(target), 120);
    });

    target.addEventListener('mouseleave', () => {
      clearTimeout(hoverTimer);
    });

    target.addEventListener('click', () => openZoom(target));
  });

  zoomBox.addEventListener('mouseleave', closeZoom);

  overlay.addEventListener('click', (e) => {
    if (e.target === overlay) closeZoom();
  });

  if (closeBtn) {
    closeBtn.addEventListener('click', closeZoom);
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && overlay.classList.contains('open')) {
      closeZoom();
    }
  });
}

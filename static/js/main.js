document.addEventListener('DOMContentLoaded', async () => {

    // --- i18n Logic ---
    let currentLang = localStorage.getItem('lang') || 'uz';
    let translations = {};

    async function loadTranslations(lang) {
        try {
            const response = await fetch(`/static/i18n/${lang}.json`);
            translations = await response.json();
            document.documentElement.lang = lang;

            const labels = { 'uz': 'O‘zbek', 'en': 'English', 'ru': 'Русский' };
            const labelEl = document.getElementById('currentLangLabel');
            if (labelEl) labelEl.textContent = labels[lang];
        } catch (e) {
            console.error("Error loading translations:", e);
        }
    }

    window.t = function (key) {
        return translations[key] || key;
    }

    function applyTranslations() {
        document.querySelectorAll('[data-i18n]').forEach(el => {
            const key = el.getAttribute('data-i18n');
            const translation = window.t(key);
            if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
                el.placeholder = translation;
            } else {
                el.innerHTML = translation;
            }
        });
    }

    document.querySelectorAll('.lang-switch').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            e.preventDefault();
            const lang = btn.getAttribute('data-lang');
            if (lang !== currentLang) {
                currentLang = lang;
                localStorage.setItem('lang', lang);
                await loadTranslations(lang);
                applyTranslations();

                // If on experiments page, simple reload to redraw charts cleanly with new language
                if (window.location.pathname === '/experiment' && window.charts && window.charts.length > 0) {
                    window.location.reload();
                }
            }
        });
    });

    await loadTranslations(currentLang);
    applyTranslations();

    // --- Theme Controller ---
    const themeToggle = document.getElementById('themeToggle');
    const themeIcon = document.getElementById('themeIcon');

    // Fallback to light if missing from localStorage, because the head script handles it before this
    let currentTheme = document.documentElement.getAttribute('data-bs-theme') || 'light';

    function updateThemeIcon(theme) {
        if (theme === 'dark') {
            themeIcon.className = 'bi bi-moon-stars-fill text-warning';
        } else {
            themeIcon.className = 'bi bi-sun-fill text-warning';
        }
    }

    updateThemeIcon(currentTheme);

    // For Chart.js colors to adapt to themes without reload
    function updateChartColors() {
        if (typeof Chart !== 'undefined' && window.charts && window.charts.length > 0) {
            const fontColor = currentTheme === 'dark' ? '#8b949e' : '#6b7280';
            Chart.defaults.color = fontColor;
            window.charts.forEach(c => {
                if (c.options.scales.x) c.options.scales.x.ticks.color = fontColor;
                if (c.options.scales.y) c.options.scales.y.ticks.color = fontColor;
                c.update();
            });
        }
    }

    if (themeToggle) {
        themeToggle.addEventListener('click', () => {
            currentTheme = currentTheme === 'light' ? 'dark' : 'light';
            document.documentElement.setAttribute('data-bs-theme', currentTheme);
            localStorage.setItem('theme', currentTheme);
            updateThemeIcon(currentTheme);
            updateChartColors();
        });
    }

    // Set initial chart default color
    if (typeof Chart !== 'undefined') {
        Chart.defaults.color = currentTheme === 'dark' ? '#8b949e' : '#6b7280';
    }


    // --- Common Image Upload Preview ---
    const imageInput = document.getElementById('imageInput');
    const imagePreview = document.getElementById('imagePreview');
    const uploadArea = document.getElementById('imageUploadArea');

    if (imageInput && imagePreview) {
        imageInput.addEventListener('change', function (e) {
            if (this.files && this.files[0]) {
                const reader = new FileReader();
                reader.onload = function (e) {
                    imagePreview.src = e.target.result;
                    imagePreview.style.display = 'block';
                    if (uploadArea) {
                        const icon = uploadArea.querySelector('i');
                        const h5 = uploadArea.querySelector('h5');
                        const p = uploadArea.querySelector('p');
                        if (icon) icon.style.display = 'none';
                        if (h5) h5.style.display = 'none';
                        if (p) p.style.display = 'none';
                    }
                }
                reader.readAsDataURL(this.files[0]);
            }
        });

        // Drag and Drop
        if (uploadArea) {
            uploadArea.addEventListener('dragover', (e) => {
                e.preventDefault();
                uploadArea.classList.add('dragover');
            });
            uploadArea.addEventListener('dragleave', (e) => {
                e.preventDefault();
                uploadArea.classList.remove('dragover');
            });
            uploadArea.addEventListener('drop', (e) => {
                e.preventDefault();
                uploadArea.classList.remove('dragover');
                if (e.dataTransfer.files.length > 0) {
                    imageInput.files = e.dataTransfer.files;
                    const event = new Event('change');
                    imageInput.dispatchEvent(event);
                }
            });
        }
    }

    // --- Embed Page ---
    const embedForm = document.getElementById('embedForm');
    if (embedForm) {
        embedForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const file = document.getElementById('imageInput').files[0];
            if (!file) {
                alert(window.t("alert.noCover"));
                return;
            }

            const formData = new FormData(embedForm);

            // UI State
            document.getElementById('embedBtn').disabled = true;
            document.getElementById('loadingState').classList.remove('d-none');
            document.getElementById('resultsSection').classList.add('d-none');

            // Progress Bar Animation Simulator
            const progressBar = document.querySelector('.progress-bar');
            let progress = 0;
            const simInterval = setInterval(() => {
                progress += Math.random() * 5;
                if (progress > 95) progress = 95; // wait for server
                progressBar.style.width = progress + '%';
            }, 500);

            try {
                const response = await fetch('/api/embed', {
                    method: 'POST',
                    body: formData
                });

                const data = await response.json();
                clearInterval(simInterval);
                progressBar.style.width = '100%';

                setTimeout(() => {
                    document.getElementById('loadingState').classList.add('d-none');
                    document.getElementById('embedBtn').disabled = false;
                    progressBar.style.width = '0%';

                    if (data.success) {
                        // Show results
                        document.getElementById('resultsSection').classList.remove('d-none');
                        document.getElementById('resPsnr').innerText = data.metrics.psnr + ' dB';
                        document.getElementById('resSsim').innerText = data.metrics.ssim;
                        document.getElementById('resMse').innerText = data.metrics.mse;
                        document.getElementById('downloadBtn').href = data.download_url;
                    } else {
                        alert(window.t("alert.error") + " " + data.error);
                    }
                }, 500);

            } catch (err) {
                clearInterval(simInterval);
                document.getElementById('loadingState').classList.add('d-none');
                document.getElementById('embedBtn').disabled = false;
                alert(window.t("alert.commErr"));
                console.error(err);
            }
        });
    }

    // --- Extract Page ---
    const extractForm = document.getElementById('extractForm');
    if (extractForm) {
        extractForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const file = document.getElementById('imageInput').files[0];
            if (!file) {
                alert(window.t("alert.noStego"));
                return;
            }

            const formData = new FormData(extractForm);

            document.getElementById('extractBtn').disabled = true;
            document.getElementById('loadingState').classList.remove('d-none');
            document.getElementById('resultsSection').classList.add('d-none');

            try {
                const response = await fetch('/api/extract', {
                    method: 'POST',
                    body: formData
                });

                const data = await response.json();

                document.getElementById('loadingState').classList.add('d-none');
                document.getElementById('extractBtn').disabled = false;

                if (data.success) {
                    document.getElementById('resultsSection').classList.remove('d-none');
                    document.getElementById('extractedText').innerText = data.text;
                } else {
                    alert(window.t("alert.extFail") + " " + data.error);
                }
            } catch (err) {
                document.getElementById('loadingState').classList.add('d-none');
                document.getElementById('extractBtn').disabled = false;
                alert(window.t("alert.commErr"));
                console.error(err);
            }
        });
    }

    // --- Experiment Page ---
    const expForm = document.getElementById('expForm');
    if (expForm) {
        expForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const file = document.getElementById('imageInput').files[0];
            if (!file) {
                alert(window.t("alert.noCover"));
                return;
            }

            const formData = new FormData(expForm);

            document.getElementById('runExpBtn').disabled = true;
            document.getElementById('loadingState').classList.remove('d-none');
            document.getElementById('analysisResults').classList.add('d-none');

            try {
                const response = await fetch('/api/run_experiment', {
                    method: 'POST',
                    body: formData
                });

                const data = await response.json();

                document.getElementById('loadingState').classList.add('d-none');
                document.getElementById('runExpBtn').disabled = false;

                if (data.success) {
                    renderExperimentResults(data.result);
                } else {
                    alert(window.t("alert.expFail") + " " + data.error);
                }
            } catch (err) {
                document.getElementById('loadingState').classList.add('d-none');
                document.getElementById('runExpBtn').disabled = false;
                alert(window.t("alert.commErr"));
                console.error(err);
            }
        });
    }

    // --- Render Charts & Tables ---
    function renderExperimentResults(res) {
        document.getElementById('analysisResults').classList.remove('d-none');

        // Table Update
        document.getElementById('t-std-psnr').innerText = res.standard.metrics.psnr.toFixed(2);
        document.getElementById('t-ga-psnr').innerText = res.ga_optimized.metrics.psnr.toFixed(2);
        document.getElementById('t-imp-psnr').innerText = '+' + res.improvement.psnr.toFixed(2);

        document.getElementById('t-std-mse').innerText = res.standard.metrics.mse.toFixed(4);
        document.getElementById('t-ga-mse').innerText = res.ga_optimized.metrics.mse.toFixed(4);
        document.getElementById('t-imp-mse').innerText = '-' + res.improvement.mse.toFixed(4);

        document.getElementById('t-std-ssim').innerText = res.standard.metrics.ssim.toFixed(4);
        document.getElementById('t-ga-ssim').innerText = res.ga_optimized.metrics.ssim.toFixed(4);
        document.getElementById('t-imp-ssim').innerText = '+' + res.improvement.ssim.toFixed(4);

        // Chart.js Update
        if (window.charts && window.charts.length > 0) {
            window.charts.forEach(c => c.destroy());
            window.charts = [];
        }

        const ctxPsnr = document.getElementById('psnrChart').getContext('2d');
        const psnrChart = new Chart(ctxPsnr, {
            type: 'bar',
            data: {
                labels: [window.t('exp.std'), window.t('exp.ga')],
                datasets: [{
                    label: 'PSNR (dB)',
                    data: [res.standard.metrics.psnr, res.ga_optimized.metrics.psnr],
                    backgroundColor: ['rgba(139, 148, 158, 0.6)', 'rgba(88, 166, 255, 0.6)'],
                    borderColor: ['#8b949e', '#58a6ff'],
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                plugins: { legend: { display: false } },
                scales: {
                    y: {
                        beginAtZero: false,
                        min: Math.floor(res.standard.metrics.psnr - 5)
                    }
                }
            }
        });

        const ctxMse = document.getElementById('mseChart').getContext('2d');
        const mseChart = new Chart(ctxMse, {
            type: 'bar',
            data: {
                labels: [window.t('exp.std'), window.t('exp.ga')],
                datasets: [{
                    label: 'MSE',
                    data: [res.standard.metrics.mse, res.ga_optimized.metrics.mse],
                    backgroundColor: ['rgba(248, 81, 73, 0.6)', 'rgba(63, 185, 80, 0.6)'],
                    borderColor: ['#f85149', '#3fb950'],
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true } }
            }
        });

        if (!window.charts) window.charts = [];
        window.charts.push(psnrChart, mseChart);
    }
});

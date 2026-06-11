/* ==========================================================================
   Chart.js Analytical Graphics Configuration (dashboard_charts.js)
   Theme-Adaptive & Responsive Redesign
   ========================================================================== */

document.addEventListener("DOMContentLoaded", function () {
    const monthlyCtx = document.getElementById("monthlyAppointmentsChart");
    const diseaseCtx = document.getElementById("diseaseFrequencyChart");
    const userCtx = document.getElementById("userRegistrationsChart");
    const doctorCtx = document.getElementById("doctorActivityChart");
    
    if (!monthlyCtx && !diseaseCtx && !userCtx && !doctorCtx) return;
    
    let chartsList = [];

    fetch("/api/medical/analytics-data/")
    .then(response => {
        if (!response.ok) throw new Error("Could not fetch analytics data");
        return response.json();
    })
    .then(data => {
        // 1. Monthly Appointments Chart (Line)
        if (monthlyCtx) {
            const chart = new Chart(monthlyCtx, {
                type: 'line',
                data: {
                    labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
                    datasets: [{
                        label: 'Appointments',
                        data: data.monthly_appointments,
                        borderColor: '#0ea5e9',
                        backgroundColor: 'rgba(14, 165, 233, 0.1)',
                        borderWidth: 3,
                        fill: true,
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false }
                    },
                    scales: {
                        y: { beginAtZero: true },
                        x: { grid: { display: false } }
                    }
                }
            });
            chartsList.push(chart);
        }
        
        // 2. Disease Frequency Chart (Doughnut)
        if (diseaseCtx) {
            const labels = data.disease_freq.map(item => item.disease);
            const counts = data.disease_freq.map(item => item.count);
            
            const chartLabels = labels.length ? labels : ['Flu', 'Cold', 'COVID-19', 'Migraine', 'Food Poisoning'];
            const chartCounts = counts.length ? counts : [12, 19, 7, 5, 3];
            
            const chart = new Chart(diseaseCtx, {
                type: 'doughnut',
                data: {
                    labels: chartLabels,
                    datasets: [{
                        data: chartCounts,
                        backgroundColor: [
                            '#ef4444', // Rose
                            '#0ea5e9', // Cyan
                            '#10b981', // Emerald
                            '#f59e0b', // Amber
                            '#8b5cf6'  // Purple
                        ],
                        borderWidth: 0
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom' }
                    }
                }
            });
            chartsList.push(chart);
        }
        
        // 3. User Registrations Chart (Bar)
        if (userCtx) {
            const rolesMap = { 'admin': 'Admins', 'doctor': 'Doctors', 'patient': 'Patients' };
            const labels = data.roles.map(item => rolesMap[item.role] || item.role);
            const counts = data.roles.map(item => item.count);
            
            const chart = new Chart(userCtx, {
                type: 'bar',
                data: {
                    labels: labels.length ? labels : ['Patients', 'Doctors', 'Admins'],
                    datasets: [{
                        label: 'Registrations',
                        data: counts.length ? counts : [84, 15, 2],
                        backgroundColor: '#0d9488', // Teal
                        borderRadius: 8
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        y: { beginAtZero: true },
                        x: { grid: { display: false } }
                    }
                }
            });
            chartsList.push(chart);
        }
        
        // 4. Doctor Specialization Activity Chart (PolarArea)
        if (doctorCtx) {
            const labels = data.specialization.map(item => item.specialization);
            const counts = data.specialization.map(item => item.count);
            
            const chart = new Chart(doctorCtx, {
                type: 'polarArea',
                data: {
                    labels: labels.length ? labels : ['General Medicine', 'Cardiology', 'Pediatrics', 'Neurology'],
                    datasets: [{
                        data: counts.length ? counts : [8, 4, 3, 2],
                        backgroundColor: [
                            'rgba(14, 165, 233, 0.6)',
                            'rgba(16, 185, 129, 0.6)',
                            'rgba(245, 158, 11, 0.6)',
                            'rgba(139, 92, 246, 0.6)'
                        ],
                        borderWidth: 0
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom' }
                    }
                }
            });
            chartsList.push(chart);
        }

        // Initialize chart options for the active theme
        updateChartThemes();

        // Setup MutationObserver to watch theme changes automatically
        const observer = new MutationObserver(() => {
            updateChartThemes();
        });
        observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    })
    .catch(err => console.error("Error loading charts:", err));

    function updateChartThemes() {
        const isDark = document.documentElement.getAttribute("data-theme") === "dark";
        const textColor = isDark ? '#94a3b8' : '#64748b';
        const gridColor = isDark ? 'rgba(255, 255, 255, 0.06)' : 'rgba(15, 23, 42, 0.06)';
        
        chartsList.forEach(chart => {
            if (!chart) return;
            
            // 1. Update general scale options
            if (chart.options.scales) {
                // X axis
                if (chart.options.scales.x) {
                    if (!chart.options.scales.x.ticks) chart.options.scales.x.ticks = {};
                    chart.options.scales.x.ticks.color = textColor;
                    if (chart.options.scales.x.grid) {
                        chart.options.scales.x.grid.color = gridColor;
                    }
                }
                // Y axis
                if (chart.options.scales.y) {
                    if (!chart.options.scales.y.ticks) chart.options.scales.y.ticks = {};
                    chart.options.scales.y.ticks.color = textColor;
                    if (chart.options.scales.y.grid) {
                        chart.options.scales.y.grid.color = gridColor;
                    }
                }
                // Polar Area radial axis
                if (chart.options.scales.r) {
                    if (!chart.options.scales.r.grid) chart.options.scales.r.grid = {};
                    chart.options.scales.r.grid.color = gridColor;
                    if (!chart.options.scales.r.ticks) chart.options.scales.r.ticks = {};
                    chart.options.scales.r.ticks.color = textColor;
                    chart.options.scales.r.ticks.backdropColor = 'transparent';
                }
            }
            
            // 2. Update legend labels color
            if (chart.options.plugins && chart.options.plugins.legend) {
                if (!chart.options.plugins.legend.labels) chart.options.plugins.legend.labels = {};
                chart.options.plugins.legend.labels.color = textColor;
            }
            
            chart.update();
        });
    }
});

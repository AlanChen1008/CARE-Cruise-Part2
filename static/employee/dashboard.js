(() => {
    if (typeof Chart === 'undefined') return;

    const palette = ['#126475', '#4a9293', '#bc813e', '#627caf', '#9d6782', '#7b888f'];
    const grid = '#dbe6ea';
    const usd = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });
    const compactUsd = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', notation: 'compact' });
    Chart.defaults.color = '#3c5665';
    Chart.defaults.font.family = 'system-ui, sans-serif';

    const common = {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: { legend: { display: false } },
    };

    function render(key, chartOptions) {
        const canvas = document.getElementById(`chart-${key}`);
        const payload = document.getElementById(`data-${key}`);
        if (!canvas || !payload) return;

        const records = JSON.parse(payload.textContent);
        const labels = records.map(record => record.label);
        const values = records.map(record => Number(record.value));
        new Chart(canvas, chartOptions(labels, values));
    }

    render('revenue', (labels, values) => ({
        type: 'bar',
        data: {
            labels,
            datasets: [{ data: values, backgroundColor: palette[0], borderRadius: 5, maxBarThickness: 46 }],
        },
        options: {
            ...common,
            scales: {
                x: { grid: { display: false }, ticks: { maxRotation: 35 } },
                y: { beginAtZero: true, grid: { color: grid }, ticks: { callback: value => compactUsd.format(value) } },
            },
            plugins: {
                ...common.plugins,
                tooltip: { callbacks: { label: context => usd.format(context.parsed.y) } },
            },
        },
    }));

    render('packages', (labels, values) => ({
        type: 'bar',
        data: {
            labels,
            datasets: [{ data: values, backgroundColor: palette[1], borderRadius: 5, maxBarThickness: 25 }],
        },
        options: {
            ...common,
            indexAxis: 'y',
            scales: {
                x: { beginAtZero: true, grid: { color: grid }, ticks: { precision: 0 } },
                y: {
                    grid: { display: false },
                    ticks: { callback: index => labels[index].length > 24 ? `${labels[index].slice(0, 23)}…` : labels[index] },
                },
            },
        },
    }));

    render('methods', (labels, values) => {
        const total = values.reduce((sum, value) => sum + value, 0);
        return {
            type: 'doughnut',
            data: {
                labels,
                datasets: [{
                    data: values,
                    backgroundColor: labels.map((_, index) => palette[index % palette.length]),
                    borderWidth: 3,
                    borderColor: '#fff',
                }],
            },
            options: {
                ...common,
                cutout: '67%',
                plugins: {
                    legend: { position: 'bottom', labels: { boxWidth: 10, usePointStyle: true, font: { size: 11 } } },
                    tooltip: {
                        callbacks: {
                            label: context => `${context.label}: ${context.raw} (${(100 * context.raw / total).toFixed(1)}%)`,
                        },
                    },
                },
            },
        };
    });
})();

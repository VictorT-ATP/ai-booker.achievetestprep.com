export const drawGraph  = function (tagId, cfg, graphType, data, height = 400, label = '# of Calls') {
    // Assumes that the Chart.js is added to the page
    let ctx = document.getElementById(tagId);
    ctx.height = height;
    const existingChart = Chart.getChart(tagId);
    if (existingChart) {
        existingChart.destroy();
    }
    new Chart(ctx, {
        type: graphType,
        data: {
            labels: Object.keys(data),
            datasets: [{
                label: label,
                data: Object.values(data),
                borderWidth: 1
            }]
        },
        options: cfg
    });
}
import { fetchInfo } from './apiService.js'
// Set a new height
const configBase = {
    backgroundColor: [
        'rgb(255 99 132/ 0.7)',
        'rgb(54 162 235/ 0.7)',
        'rgb(255 205 86 / 0.7)',
        'rgb(124 211 77 / 0.7)'
    ],
    borderColor: [
        'rgb(255, 99, 132)',
        'rgb(54, 162, 235)',
        'rgb(255, 205, 86)',
        'rgb(124 211 77)'
    ],
    cutout: '45%',
    hoverOffset: 4
}

function drawGraph(tagId, cfg, graphType, data) {
    let graphHeight = window.innerHeight * 0.235;
    let ctx = document.getElementById(tagId);
    ctx.height = graphHeight;
    const existingChart = Chart.getChart(tagId);
    if (existingChart) {
        existingChart.destroy();
    }
    new Chart(ctx, {
        type: graphType,
        data: {
            labels: Object.keys(data),
            datasets: [{
                label: '# of Calls',
                data: Object.values(data),
                borderWidth: 1
            }]
        },
        options: cfg
    });

    ctx = document.getElementById('campaignView');
    ctx.height = graphHeight;
}

/*

let dntCfg = Object.assign({}, configBase)
dntCfg = {...dntCfg, scales: {x: {display: true}}}

new Chart(ctx, {
    type: 'doughnut',
    data: {
        labels: ['Getting Cold', 'Cold Never Spoke to', 'New Lead No Apt Status', 'New Lead First Day'],
        datasets: [{
            label: '# of Calls',
            data: [83,138,260,15],
            borderWidth: 1
        }]
    },
    options: dntCfg
});
*/
const app = Vue.createApp({
    data() {
        return { agentId: '',
        agents: []}
    },
    methods: {
        async refresh(agentId) {
            const response = await fetchInfo('/api/v1/status-details/' + agentId)
            let barCfg = Object.assign({}, configBase)
            barCfg['indexAxis']='y'
            const data = {
                'Booked' : 0,
                'Answered': 11,
                'Voicemail' : 245,
                'Failed' : 240
            }
            drawGraph('globalView', barCfg, 'bar',data)
            console.log(response)
        }
    },
    async mounted() {
        this.agents = await fetchInfo('/api/v1/agents')
        if(this.agents.length > 0) this.agentId = this.agents[0].id
    },
    template: document.getElementById('dashboard-template').innerHTML
})
app.mount('#app')

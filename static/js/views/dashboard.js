import { fetchInfo } from '../components/apiService.js'
import { drawGraph } from "../components/drawGraph.js";
import { notify } from "../components/notify.js";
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

const DEFAULT_AGENT_ID = 'defaultAgentId'

const app = Vue.createApp({
    data() {
        return { agentId: '',
            isLoadingAgents: false,
            isLoadingData: false,
            agents: []}
    },
    methods: {
        async refresh(agentId) {
            localStorage.setItem(DEFAULT_AGENT_ID,agentId)
            this.isLoadingData = true;
            const details = await fetchInfo('/api/v1/status-details/' + agentId)
            const metrics = details.count_details
            let barCfg = Object.assign({}, configBase)
            barCfg['indexAxis']='y'
            let data = {
                'Booked' : metrics.booked,
                'Answered': metrics.success,
                'Voicemail' : metrics.voicemail,
                'Failed' : metrics.subtotal - (metrics.voicemail + metrics.success)
            }
            this.isLoadingData = false;
            const graphHeight = 300;//window.innerHeight * 0.235;
            drawGraph('globalView', barCfg, 'bar',data, graphHeight)

            let dntCfg = Object.assign({}, configBase)
            dntCfg = {...dntCfg, scales: {x: {display: true}}}
            data = {}
            metrics.campaigns.forEach(m=> data[m.name] = m.subtotal);
            drawGraph('campaignView', dntCfg, 'doughnut',data, graphHeight)
        }
    },
    async mounted() {
        this.isLoadingAgents = true
        const fetchedAgents = await fetchInfo('/api/v1/agents')
        if (fetchedAgents?.status != "ok") {
            notify(fetchedAgents?.error ?? "Could not load agents");
        }
        this.agents = fetchedAgents?.content ?? []
        if(Array.isArray(this.agents) && this.agents.length > 0) {
            const prevAgentId = localStorage.getItem(DEFAULT_AGENT_ID)
            if(prevAgentId && this.agents.filter(a=>a.id === prevAgentId).length > 0) {
                this.agentId = prevAgentId
            } else {
                this.agentId = this.agents[0].id
            }
            this.refresh(this.agentId);
        }
        this.isLoadingAgents = false
    },
    template: document.getElementById('dashboard-template').innerHTML
})
app.mount('#app')

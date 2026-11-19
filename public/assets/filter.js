const hardware = document.querySelector('#hardware');
const topology = document.querySelector('#topology');
const cards = [...document.querySelectorAll('.report-card')];
const count = document.querySelector('#result-count');
const empty = document.querySelector('#empty');

function filterReports() {
  let visible = 0;
  for (const card of cards) {
    const matchesHardware = !hardware.value || card.dataset.family === hardware.value;
    const matchesTopology = !topology.value || card.dataset.tp === topology.value;
    card.hidden = !(matchesHardware && matchesTopology);
    if (!card.hidden) visible += 1;
  }
  count.textContent = `${visible} / ${cards.length} 份报告`;
  empty.hidden = visible > 0;
}

hardware.addEventListener('change', filterReports);
topology.addEventListener('change', filterReports);
window.addEventListener('pageshow', filterReports);
filterReports();
document.querySelector('.filters').hidden = false;

import {flat, layers, needs} from './layers.mjs';

const home = {
  name: 'Powder snow',
  // Two halves, so a narrow screen can put each on its own line.
  says: matchMedia('(pointer: coarse)').matches
    ? ['Draw in the snow · Tap to walk · Throw the ball', 'Drag the sun · Two fingers to look around']
    : ['Draw in the snow · Click to walk · Throw the ball', 'Drag the sun · Right-drag to look around'],
  icon: ['M12 2v20M3.3 7l17.4 10M20.7 7L3.3 17', 'M9 3.5L12 6l3-2.5M9 20.5l3-2.5 3 2.5'],
};
const introSeconds = 1.8;
const stepSeconds = 3.4;

// The switches, the captions and the tour. The snow keeps moving while a reader pauses
// the tour or changes a switch by hand. `onSwitch` gets every switch after a change, and
// `onStep` the layer the tour has moved on to.
export function breakdown(onSwitch, onStep) {
  const find = selector => document.querySelector(selector);
  const panel = find('aside'), expand = find('#expand'), list = find('#layers'), rows = find('#rows'), all = find('#all'), play = find('#play');
  const compact = matchMedia('(max-width: 940px), (max-height: 620px)');
  const drawer = matchMedia('(max-width: 665px) and (min-height: 481px)');
  const inputs = new Map();
  let stage = null, running = false, elapsed = 0, finished = false;

  function disclose(open) {
    if (!open && panel.contains(document.activeElement)) expand.focus({preventScroll: true});
    expand.setAttribute('aria-expanded', String(open));
    panel.classList.toggle('open', open);
    list.inert = !open;
  }
  const placeAll = () => (drawer.matches ? rows : find('#panel-head')).append(all);
  expand.onclick = () => disclose(list.inert);
  compact.onchange = () => disclose(!compact.matches);
  drawer.onchange = placeAll;
  document.addEventListener('pointerdown', event => {
    if (compact.matches && !panel.contains(event.target) && !list.inert) disclose(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    if (stage !== null) finish(); else disclose(false);
  });

  let group = null;
  for (const layer of layers) {
    if (layer.group !== group) {
      group = layer.group;
      rows.append(Object.assign(document.createElement('h2'), {textContent: group}));
    }
    const row = document.createElement('label'), input = document.createElement('input'), icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    icon.setAttribute('viewBox', '0 0 24 24');
    icon.setAttribute('aria-hidden', 'true');
    icon.innerHTML = drawing(layer.icon);
    Object.assign(input, {type: 'checkbox', role: 'switch', id: layer.key, checked: true});
    input.setAttribute('aria-description', layer.says);
    row.append(icon, layer.name, input);
    rows.append(row);
    inputs.set(layer.key, input);
    input.onchange = () => {
      if (stage !== null) finish();
      sync();
    };
  }
  placeAll();
  disclose(!compact.matches);

  // Some layers show nothing without another one. Gray those out, but remember the
  // reader's choice for when they come back.
  const nameOf = key => layers.find(layer => layer.key === key).name;
  function sync() {
    for (const [key, input] of inputs) {
      input.disabled = key in needs && !inputs.get(needs[key]).checked;
      input.parentElement.title = input.disabled ? `Turn on ${nameOf(needs[key])} to see ${nameOf(key).toLowerCase()}.` : input.getAttribute('aria-description');
      input.parentElement.classList.toggle('current', stage > 0 && key === layers[stage - 1].key);
    }
    all.textContent = everythingOn() ? 'Hide all' : 'Show all';
    onSwitch(Object.fromEntries([...inputs].map(([key, input]) => [key, input.checked])));
  }
  const everythingOn = () => [...inputs.values()].every(input => input.checked);
  function showFirst(count) {
    layers.forEach(({key}, i) => { inputs.get(key).checked = i < count; });
    sync();
  }
  all.onclick = () => {
    const count = everythingOn() ? 0 : layers.length;
    finish();
    showFirst(count);
  };

  function caption({name, says, icon}) {
    find('h1').textContent = name;
    find('#description').replaceChildren(...[says].flat().map(textContent => Object.assign(document.createElement('span'), {textContent})));
    find('#mark').innerHTML = drawing(icon);
  }
  function show(index) {
    stage = index;
    elapsed = 0;
    const step = index ? layers[index - 1] : flat;
    onStep(step.key);
    showFirst(index);
    caption(step);
    if (index && !list.inert) inputs.get(step.key).parentElement.scrollIntoView({block: 'nearest'});
  }
  function run(active) {
    running = active;
    play.querySelector('span').textContent = running ? 'Pause breakdown' : stage !== null ? 'Resume breakdown' : finished ? 'Replay breakdown' : 'Play breakdown';
    find('#play-icon').setAttribute('d', running ? 'M4 2h4v16H4z M12 2h4v16h-4z' : 'M5 2.8Q5 1 7 2L18 9Q19 10 18 11L7 18Q5 19 5 17Z');
  }
  function finish() {
    const touring = stage !== null;
    stage = null;
    caption(home);
    run(false);
    sync();
    if (touring) onStep(null);
  }
  play.onclick = () => {
    if (compact.matches) disclose(false);
    if (stage === null) show(0);
    run(!running);
  };
  caption(home);
  sync();

  // Called every frame. Returns how far the tour is through its step, or null.
  return seconds => {
    if (running && (elapsed += seconds) >= (stage ? stepSeconds : introSeconds)) {
      if (stage === layers.length) { finished = true; finish(); } else show(stage + 1);
    }
    return stage === null ? null : elapsed / (stage ? stepSeconds : introSeconds);
  };
}

const drawing = ([plain, bright]) => `<path d="${plain}"/><path class="accent" d="${bright}"/>`;

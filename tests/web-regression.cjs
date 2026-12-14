// Run with Node.js and jsdom. No real provider, credentials, or device are needed.
const fs = require('fs');
const assert = require('assert');
const { JSDOM, VirtualConsole } = require('jsdom');
const html = fs.readFileSync('index.html', 'utf8');
let height = 900;
let abortedSeries = false;
const virtualConsole = new VirtualConsole();
const errors = [];
virtualConsole.on('jsdomError', error => errors.push(error.message));
const dom = new JSDOM(html, {
  url: 'http://localhost:8000/', runScripts: 'dangerously', pretendToBeVisual: true, virtualConsole,
  beforeParse(w) {
    Object.defineProperty(w, 'innerWidth', { configurable: true, get: () => 1600 });
    Object.defineProperty(w, 'innerHeight', { configurable: true, get: () => height });
    Object.defineProperty(w.HTMLElement.prototype, 'offsetWidth', { get: () => 100 });
    Object.defineProperty(w.HTMLElement.prototype, 'offsetHeight', { get: () => 100 });
    w.HTMLMediaElement.prototype.pause = () => {};
    w.HTMLMediaElement.prototype.load = () => {};
    w.Image = class { constructor(){this.naturalWidth=1600;this.naturalHeight=900} set src(v){this._src=v;if(v.includes('vertical')){this.naturalWidth=500;this.naturalHeight=900}setTimeout(()=>this.onload?.(),0)} };
    w.CSS = { escape: s => s.replace(/"/g, '\\"') };
    w.fetch = (url, options = {}) => {
      const action = new URL(url).searchParams.get('action');
      if (action === 'get_series_info') {
        return new Promise((resolve, reject) => {
          options.signal.addEventListener('abort', () => {
            abortedSeries = true;
            const e = new Error('cancelado'); e.name = 'AbortError'; reject(e);
          });
        });
      }
      const channels = Array.from({ length: 180 }, (_, i) => ({ stream_id: i + 1, name: `Canal ${i}`, category_id: '1', stream_icon: `https://images.test/channel-${i}.png` }));
      const movies = Array.from({ length: 90 }, (_, i) => ({ stream_id: i + 1, name: `Filme ${i}`, category_id: '2', stream_icon: 'https://images.test/poster.jpg', rating: i===0?'4':'0', rating_5based: i===1?'4.9':'0', added: String(1700000000+i) }));
      const series = Array.from({ length: 90 }, (_, i) => ({ series_id: i + 1, name: `Série ${i}`, category_id: '3', rating: i===1?'9':'1', last_modified: String(1700000000+i) }));
      const data = action === 'get_live_streams' ? channels : action === 'get_live_categories' ? [{ category_id: '1', category_name: 'TV' }]
        : action === 'get_vod_streams' ? movies : action === 'get_vod_categories' ? [{ category_id: '2', category_name: 'Drama' }]
        : action === 'get_series' ? series : action === 'get_series_categories' ? [{ category_id: '3', category_name: 'Drama' }]
        : action === 'get_vod_info' ? { info: { backdrop_path: [new URL(url).searchParams.get('vod_id')==='3'?'https://images.test/vertical.jpg':'https://images.test/backdrop.jpg'] } } : action === 'get_short_epg' ? { epg_listings: [] } : { user_info: { auth: 1, status: 'Active' } };
      const body = JSON.stringify(data);
      return Promise.resolve({ ok: true, status: 200, text: async () => body });
    };
  }
});
const w = dom.window, d = w.document;
const click = selector => { const el = d.querySelector(selector); assert(el, `não encontrado: ${selector}`); el.click(); };
const screen = () => d.querySelector('.screen.on').id;
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
(async () => {
  const manifest=fs.readFileSync('app/src/main/AndroidManifest.xml','utf8');
  const activity=fs.readFileSync('app/src/main/java/br/com/vitraplayer/MainActivity.java','utf8');
  assert(manifest.includes('android:screenOrientation="sensorLandscape"'));
  assert(activity.includes('setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE)'));
  assert.equal(screen(), 's-login');
  await delay(950); assert(d.querySelector('#launch-splash').hidden, 'splash deve encerrar após a inicialização');
  assert(d.documentElement.style.getPropertyValue('--app-bg').includes('data:image/jpeg;base64,'), 'fundo não está na camada de viewport');
  assert(/#viewport\{[^}]*background-size:cover/.test(html), 'fundo não cobre a janela');
  const input = d.querySelector('#host'); input.value = 'http://example.test'; input.focus();
  input.getBoundingClientRect = () => ({ top: 330, bottom: 400, left: 400, right: 1000, width: 600, height: 70 });
  const scaleBefore = d.querySelector('#stage').style.transform;
  height = 300; w.dispatchEvent(new w.Event('resize'));
  assert.equal(d.querySelector('#stage').style.transform, scaleBefore, 'teclado não pode alterar a escala');
  assert(parseFloat(d.querySelector('#stage').style.top) < 450, 'campo deve permanecer acessível');
  input.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  assert.equal(input.value, 'http://example.test', 'Voltar não deve apagar o texto digitado');
  height = 900; w.dispatchEvent(new w.Event('resize'));
  d.querySelector('#user').value = 'teste'; d.querySelector('#password').value = 'senha';
  click('[data-a=connect]'); await delay(250);
  assert.equal(screen(), 's-home', 'login simulado falhou');
  assert(d.querySelector('#hero').textContent.includes('Filme 1'), 'Home deve priorizar a maior nota, inclusive rating_5based');
  assert(d.querySelector('#hero').textContent.includes('9.8'));
  assert(!d.querySelector('#hero .poster-main, #hero .poster-blur'), 'Hero não deve exibir capa enquanto carrega');
  assert(d.querySelector('#hero .hero-wallpaper .landscape-img'));
  await delay(100); assert(!w.eval("heroMovies().some(([m])=>m.t==='Filme 2')"), 'capa vertical não pode entrar no Hero');
  assert(Object.keys(JSON.parse(w.localStorage.getItem('vitra_backdrops') || w.localStorage.getItem('backdrops') || '{}')).length || w.eval("Object.keys(storage.get('backdrops',{})).length"), 'backdrop deve ser armazenado no cache');
  const recent = d.querySelector('.rc'), hero = d.querySelector('#hero');
  assert(recent && hero && recent.parentElement.style.left === '28px', 'canais precisam permanecer à esquerda');
  const shell = () => d.querySelector('.screen.on > .shared-panel');
  const reference = shell().getAttribute('style');
  for (const section of ['movies', 'series', 'watch', 'settings', 'tv']) {
    w.go(section);
    assert(shell(), `${section}: painel compartilhado ausente`);
    assert.equal(shell().getAttribute('style'), reference, `${section}: geometria diferente da Home`);
    assert.equal(d.querySelectorAll('.screen.on .navpill .tb').length, 6);
    assert.equal(d.querySelectorAll('.screen.on > .shared-dock .di').length, 7);
  }
  const destinations = ['home', 'tv', 'movies', 'series', 'watch', 'favorites'];
  assert.deepEqual([...d.querySelectorAll('.screen.on .navpill .tb')].map(x => x.dataset.v), destinations);
  assert.deepEqual([...d.querySelectorAll('.screen.on .shared-dock .di')].map(x => x.dataset.v), [...destinations, 'settings']);
  for (const origin of ['.navpill', '.shared-dock']) {
    for (const destination of destinations) {
      click(`.screen.on ${origin} [data-v=${destination}]`);
      assert.equal(d.querySelector('.screen.on .navpill .tb.on').dataset.v, destination, `${origin}: aba ${destination}`);
      assert.equal(d.querySelector('.screen.on .shared-dock .di.on').dataset.v, destination, `${origin}: lateral ${destination}`);
    }
  }
  click('.screen.on .shared-dock [data-v=settings]');
  assert.equal(d.querySelector('.screen.on .shared-dock .di.on').dataset.v, 'settings');
  assert.equal(d.querySelectorAll('.screen.on .navpill [data-v=settings]').length, 0);
  w.go('watch'); assert(d.querySelector('#whead .pl').textContent.startsWith('Watch List'), 'Watch List deve ser a primeira pasta');
  w.go('movies'); assert(d.querySelector('#mgrid .mcard').textContent.includes('Filme 1'));
  click('#mpills [data-a=sort][data-v=az]'); assert(d.querySelector('#mgrid .mcard').textContent.includes('Filme 0'));
  click('#mpills [data-a=sort][data-v=recent]'); assert(d.querySelector('#mgrid .mcard').textContent.includes('Filme 89'));
  w.go('series'); assert(d.querySelector('#sgrid .scard').textContent.includes('Série 1'));
  click('#spills [data-a=sort][data-v=recent]'); assert(d.querySelector('#sgrid .scard').textContent.includes('Série 89'));
  w.go('movies'); click('#mgrid .mcard'); assert.equal(screen(), 's-mdetail');
  assert.equal(shell().getAttribute('style'), reference); assert.equal(d.querySelector('.screen.on .shared-dock .on').dataset.v, 'movies');
  w.go('movies'); click('#mgrid .watch-heart');
  w.go('watch'); assert.equal(d.querySelectorAll('#wgrid .wcard').length, 1, 'coração deve adicionar filme');
  click('#wgrid .watch-heart'); assert.equal(d.querySelectorAll('#wgrid .wcard').length, 0, 'coração deve remover item');
  w.go('home');
  const search = d.querySelector('#q-home'); search.value = 'Filme 1';
  search.dispatchEvent(new w.KeyboardEvent('keydown', { key:'Enter', bubbles:true }));
  assert(d.querySelector('.global-results [data-a=movie]'), 'busca global deve localizar filmes');
  click('#s-home .navpill [data-v=home]');
  click('#s-home [data-v=tv]');
  assert.equal(d.querySelectorAll('#tvgrid .tvc').length, 50, 'TV deve renderizar em lotes');
  click('#tvgrid [data-a=more]'); assert.equal(d.querySelectorAll('#tvgrid .tvc').length, 100);
  click('#tvgrid .fav-button'); click('#tvpills [data-v=Favoritos]');
  assert.equal(d.querySelectorAll('#tvpills .pl').length, 1, 'favoritos devem ter apenas um filtro');
  assert.equal(d.querySelectorAll('#tvgrid .tvc').length, 1, 'favoritos devem conter apenas canais selecionados');
  const mini = []; w.VitraAndroid = { playMini: (...args) => mini.push(['play', ...args]), stopMini: () => mini.push(['stop']), play: (...args) => mini.push(['full', ...args]) };
  click('#tvgrid .tvc'); await delay(70); assert.equal(screen(), 's-epg'); assert.equal(shell().getAttribute('style'), reference);
  assert(d.querySelector('#epg-video-box') && d.querySelector('#eright .mini .epg-live-label').textContent === 'AO VIVO');
  assert(!mini.some(x=>x[0]==='play'), 'abrir EPG não deve reproduzir automaticamente');
  assert(!d.querySelector('#epg-video-box .chip'), 'badge não pode cobrir o vídeo');
  assert(d.querySelector('#eright .mini-heading .epg-live-label'), 'badge deve ficar nas informações');
  const logoUrl=()=>d.querySelector('#eright .epg-selected-logo img')?.getAttribute('src');
  assert.equal(logoUrl(),'https://images.test/channel-0.png', 'painel direito deve exibir logo do canal selecionado');
  assert.equal(d.querySelector('#eright .epg-selected-logo img').getAttribute('referrerpolicy'),'no-referrer');
  const rows=d.querySelectorAll('#elist .erow'); assert(rows.length>1);
  const initial=mini.filter(x=>x[0]==='full').length;
  rows[1].focus(); await delay(70); assert(!mini.some(x=>x[0]==='play'), 'navegar não deve reproduzir');
  rows[1].click(); await delay(70); assert(mini.some(x=>x[0]==='play'), 'seleção deve iniciar prévia'); assert.equal(logoUrl(),'https://images.test/channel-1.png', 'logo deve acompanhar o canal'); assert.equal(mini.filter(x=>x[0]==='full').length,initial, 'primeiro clique no outro canal apenas seleciona');
  rows[1].click(); assert.equal(mini.filter(x=>x[0]==='full').length,initial+1, 'segundo clique abre em tela cheia');
  click('#eright .mini'); assert(mini.some(x=>x[0]==='full'), 'abrir player principal');
  assert(mini.findLastIndex(x=>x[0]==='stop') < mini.findLastIndex(x=>x[0]==='full'), 'mini deve parar antes do player principal');
  w.vitraNativeBack(); assert.equal(screen(), 's-tv');

  click('.screen.on .shared-dock [data-v=settings]'); w.vitraNativeBack(); assert.equal(screen(), 's-tv');
  w.go('series'); assert.equal(d.querySelectorAll('#sgrid .scard').length, 50, 'séries devem renderizar em lotes');
  click('#sgrid .scard'); await delay(20);
  assert.equal(screen(), 's-sdetail', 'detalhes não devem esperar resposta de rede');
  assert.equal(shell().getAttribute('style'), reference); assert.equal(d.querySelector('.screen.on .shared-dock .on').dataset.v, 'series');
  assert(d.querySelector('#eps').textContent.includes('Carregando'), 'estado de carregamento ausente');
  w.vitraNativeBack(); await delay(30);
  assert.equal(screen(), 's-series', 'Voltar deve sair durante carregamento'); assert(abortedSeries, 'requisição deve ser cancelada ao voltar');
  assert.equal(w.eval('(()=>{const a=[];replaceArray(a,Array.from({length:150000},(_,i)=>i));return a.length})()'), 150000, 'listas grandes devem evitar limite de argumentos');
  w.go('login'); click('[data-a=saved]'); assert(d.querySelector('#saved-lists-dialog'), 'listas salvas devem abrir modal controlável');
  w.vitraNativeBack(); assert(!d.querySelector('#saved-lists-dialog'), 'Voltar deve fechar modal');
  assert.deepEqual(errors, []);
  console.log('OK: fundo, teclado, login, paginação, favoritos, modal e Voltar/cancelamento.');
  dom.window.close();
})().catch(error => { console.error(error); dom.window.close(); process.exitCode = 1; });

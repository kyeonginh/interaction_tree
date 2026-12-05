import { initializeApp } from 'firebase/app';
import { getAuth, signInAnonymously, signInWithEmailAndPassword, connectAuthEmulator, setPersistence, browserSessionPersistence } from 'firebase/auth';
import { getDatabase, ref, push, set, get, onValue, connectDatabaseEmulator } from 'firebase/database';

const el = id => document.getElementById(id);
const page = document.body.dataset.page;
const staff = page === 'donate' && new URLSearchParams(location.search).has('staff');
const kind = staff ? 'purchase' : page === 'join' ? 'join' : 'donation';
const role = staff ? 'staff' : page === 'screen' ? 'display' : null;
const status = message => { el('status').textContent = message; };
const button = el('action')?.querySelector('button');
const local = !window.eventFirebase && ['localhost','127.0.0.1'].includes(location.hostname);

function startScreen(db) {
  el('stage').hidden = false;
  let seen = null;
  const queue = [];
  let timer;
  function showNext() {
    const event = queue.shift();
    if (!event) { timer = null; return; }
    el('headline').textContent = event.kind === 'join' ? event.name + '님, 반가워요!' :
      event.kind === 'purchase' ? '구매 한 건이 더해졌어요' : '기부에 참여했어요';
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      el('headline').animate([{opacity:0, transform:'translateY(18px)'},{opacity:1, transform:'none'}],350);
    }
    timer = setTimeout(showNext, queue.length > 8 ? 550 : 1800);
  }
  onValue(ref(db,'events'), snapshot => {
    const keys = new Set();
    const counts = {purchase:0, donation:0};
    let lastName;
    snapshot.forEach(child => {
      const event = child.val();
      keys.add(child.key);
      if (event.kind === 'join') lastName = event.name;
      else counts[event.kind]++;
      if (seen && !seen.has(child.key)) queue.push(event);
    });
    if (!seen && lastName) el('headline').textContent = lastName + '님, 반가워요!';
    seen = keys;
    for (const [key,count] of Object.entries(counts)) el(key).textContent = count;
    if (!timer) showNext();
  }, () => { el('stage').hidden = true; status('화면 조회 권한을 확인해 주세요.'); });
  onValue(ref(db,'.info/connected'), s => status(s.val() ? '' : '다시 연결하는 중이에요.'));
}

async function start() {
  if (!window.eventFirebase && !local) throw Error('config');
  const app = initializeApp(window.eventFirebase || {
    projectId:'demo-interaction-tree', apiKey:'demo-key',
    databaseURL:'https://demo-interaction-tree-default-rtdb.firebaseio.com'
  });
  const auth = getAuth(app);
  const db = getDatabase(app);
  if (local) {
    connectAuthEmulator(auth,'http://' + location.hostname + ':9099',{disableWarnings:true});
    connectDatabaseEmulator(db,location.hostname,9000);
  }
  await setPersistence(auth,browserSessionPersistence);
  await auth.authStateReady();
  if (staff) {
    document.querySelector('h1').textContent = '구매 기록';
    button.textContent = '구매 1건 기록';
  }
  async function ready(user) {
    if (role && (await get(ref(db,'roles/'+user.uid))).val() !== role) throw Error('role');
    if (el('login')) el('login').hidden = true;
    status('');
    if (page === 'screen') { startScreen(db); return; }
    const form = el('action');
    form.hidden = false;
    const key = 'pending-'+kind+'-'+user.uid;
    let pending = JSON.parse(sessionStorage.getItem(key) || 'null');
    if (pending?.value.name) el('name').value = pending.value.name;
    button.disabled = false;
    form.onsubmit = async e => {
      e.preventDefault();
      if (button.disabled) return;
      const name = el('name')?.value.trim();
      if (kind === 'join' && !name) { status('이름이나 별명을 입력해 주세요.'); return; }
      button.disabled = true;
      try {
        pending ??= {id:push(ref(db,'events')).key, value:{owner:user.uid,kind,...(kind === 'join' ? {name} : {})}};
        sessionStorage.setItem(key,JSON.stringify(pending));
        status('저장 중이에요.');
        await set(ref(db,'events/'+pending.id),pending.value);
        sessionStorage.removeItem(key);
        pending = null;
        status(kind === 'join' ? '등록했어요. 행사장 화면을 봐 주세요!' : '한 건을 기록했어요.');
        if (staff) setTimeout(() => {button.disabled = false;},800);
      } catch {
        status('저장하지 못했어요. 연결과 권한을 확인하고 다시 눌러 주세요.');
        button.disabled = false;
      }
    };
  }
  if (!role) {
    const user = auth.currentUser || (await signInAnonymously(auth)).user;
    await ready(user);
    return;
  }
  if (button) el('action').hidden = true;
  if (auth.currentUser && !auth.currentUser.isAnonymous) {
    try { await ready(auth.currentUser); return; } catch { /* 다른 운영 계정으로 로그인 */ }
  }
  el('login').hidden = false;
  el('login').onsubmit = async e => {
    e.preventDefault();
    try {
      const result = await signInWithEmailAndPassword(auth,el('email').value.trim(),el('password').value);
      el('password').value = '';
      await ready(result.user);
    } catch { status('이메일, 비밀번호와 운영 권한을 확인해 주세요.'); }
  };
}
start().catch(() => status('연결할 수 없어요. Firebase 설정과 네트워크를 확인해 주세요.'));

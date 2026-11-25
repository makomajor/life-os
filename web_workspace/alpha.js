"use strict";
(() => {
  const params = new URLSearchParams(location.search);
  const lang = ["de", "en", "ru"].includes(params.get("lang")) ? params.get("lang") : "de";
  const li = { de: 0, en: 1, ru: 2 }[lang];
  const D = {
    liveWindow: ["Live-Fenster", "Live window", "Окно активности"], companion: ["Dein persönlicher Assistent", "Your personal assistant", "Твой личный ассистент"],
    greeting: ["Hier, Commander.", "Here, Commander.", "Здесь, Commander."], purpose: ["Ein Gespräch. Unsere Arbeit im Blick.", "One conversation. Our work in view.", "Один разговор. Вся работа перед тобой."],
    voiceSettings: ["Stimme einstellen", "Voice settings", "Настроить голос"], voice: ["Stimme", "Voice", "Голос"], autoSpeak: ["Neue Antworten vorlesen", "Read new answers aloud", "Озвучивать новые ответы"], stopSpeech: ["Vorlesen stoppen", "Stop speaking", "Остановить речь"], voiceNote: ["Wiedergabe mit Systemstimmen. Diktat hängt vom Browser ab.", "Playback uses system voices. Dictation depends on the browser.", "Озвучка использует системные голоса. Диктовка зависит от браузера."],
    conversation: ["GESPRÄCH", "CONVERSATION", "ДИАЛОГ"], ourChat: ["Unser Raum", "Our space", "Наше пространство"], exportChat: ["Exportieren", "Export", "Экспорт"], write: ["An ALPHA schreiben", "Write to ALPHA", "Написать ALPHA"], shareContext: ["Life-OS-Kontext mitsenden", "Include Life OS context", "Передать контекст Life OS"], viewContext: ["Ansehen", "View", "Посмотреть"], separateChat: ["Dieses Gespräch bleibt in Life OS. Es ist unabhängig vom Codex-App-Chat.", "This conversation is saved in Life OS, separately from the Codex app chat.", "Этот диалог сохраняется в Life OS отдельно от чата приложения Codex."],
    dictate: ["Diktieren", "Dictate", "Диктовка"], cancel: ["Stoppen", "Stop", "Стоп"], send: ["Senden", "Send", "Отправить"], now: ["Jetzt", "Now", "Сейчас"], prologue: ["Prolog", "Prologue", "Пролог"], foundation: ["Unser neues Fundament", "Our new foundation", "Создаём новую базу"], foundationNote: ["Gespräch, Kontext, Ergebnisse und sichtbare Arbeit an einem Ort.", "Conversation, context, results and visible actions together.", "Разговор, контекст, результаты и видимая работа в одном месте."], tasks: ["Life-OS-Aufgaben", "Life OS tasks", "Задачи Life OS"], openLife: ["Öffnen", "Open", "Открыть"], decisions: ["Entscheidungsvorschläge", "Decisions to consider", "Решения для обсуждения"], results: ["Ergebnisse und nächste Schritte", "Results and next steps", "Результаты и следующие шаги"], activity: ["Aktivität", "Activity", "Активность"], allActivity: ["Gesamte Aktivität öffnen", "Open full activity window", "Открыть всю ленту действий"], selectedContext: ["Ausgewählter Life-OS-Kontext", "Selected Life OS context", "Выбранный контекст Life OS"], close: ["Schließen", "Close", "Закрыть"], contextNote: ["Wird nur mit aktivierter Auswahl beim Senden an Codex übertragen.", "Sent to Codex only when selected and you send a message.", "Передаётся Codex только при включённом флажке и отправке сообщения."],
    readOnly: ["Codex · nur lesen", "Codex · read only", "Codex · режим чтения"], missing: ["Codex nicht installiert", "Codex not installed", "Codex не установлен"], ready: ["Bereit für dein Anliegen", "Ready for your request", "Готов к твоему поручению"], thinking: ["Ich formuliere die Antwort…", "Preparing a response…", "Формирую ответ…"], noTasks: ["Keine offenen Aufgaben. Keine Beispiele hinzugefügt.", "No open tasks. No examples added.", "Открытых задач нет. Примеры не добавлялись."], noDecisions: ["Vorschläge aus unseren Gesprächen erscheinen hier.", "Proposals from our conversations appear here.", "Здесь появятся предложения из нашего разговора."], noResults: ["Ergebnisse und vorgeschlagene Schritte erscheinen nach einer Antwort.", "Results and proposed steps appear after an answer.", "Результаты и предложенные шаги появятся после ответа."], noActivity: ["Noch keine aufgezeichneten Aktionen.", "No actions recorded yet.", "Действия ещё не зарегистрированы."], welcome: ["Was nehmen wir uns vor?", "What shall we work on?", "С чего начнём, Commander?"], welcomeText: ["Ich bin ALPHA. Hier behalten wir unser Gespräch, Entscheidungen und Ergebnisse zusammen. Für die erste Verbindung nutze ich Codex im Lesemodus.", "I’m ALPHA. Here we keep our conversation, decisions and results together. The first connection uses Codex in read-only mode.", "Я ALPHA. Здесь сохраняются наш разговор, решения и результаты. Первое подключение к Codex работает в режиме чтения."], prompt1: ["Hilf mir, das nächste konkrete Ergebnis für ALPHA zu bestimmen.", "Help me choose the next concrete result for ALPHA.", "Помоги выбрать следующий конкретный результат для ALPHA."], prompt2: ["Erkläre, wie unser Chat, Kontext und Aktivitäten zusammenarbeiten.", "Explain how our chat, context and activity work together.", "Объясни, как связаны наш чат, контекст и лента действий."], listen: ["Anhören", "Listen", "Озвучить"], proposed: ["Vorschlag", "Proposed", "Предложение"], reported: ["Im Gespräch berichtet", "Reported in conversation", "Сообщено в диалоге"], details: ["Details", "Details", "Подробности"], offline: ["Server nicht erreichbar. Entwurf bleibt erhalten.", "Server unreachable. Your draft is preserved.", "Сервер недоступен. Черновик сохранён."], notVoice: ["Dieser Browser unterstützt diese Sprachfunktion nicht.", "This browser does not support this voice feature.", "Этот браузер не поддерживает эту голосовую функцию."], listening: ["Diktat läuft…", "Listening…", "Слушаю диктовку…"], saved: ["Gespräch in SQLite gespeichert", "Conversation saved in SQLite", "Диалог сохраняется в SQLite"], noSystemVoice: ["Systemstandard", "System default", "Системный голос"], activityNote: ["Aufgezeichnete Aktionen dieses Auftrags, kein Systemmonitor.", "Recorded actions for this task, not a system monitor.", "Зарегистрированные действия этого задания, не системный монитор."], loggedOut: ["Bitte in Life OS anmelden", "Please sign in to Life OS", "Войди в Life OS"], unavailable: ["Verbindung noch nicht geprüft", "Connection not tested yet", "Подключение ещё не проверено"], speaking: ["ALPHA spricht", "ALPHA is speaking", "ALPHA говорит"]
  };
  Object.assign(D, {
    modelLoading:["3D-Modell wird geladen…","Loading 3D model…","Загружаю 3D-модель…"],
    modelLabel:["Drehbares ALPHA-3D-Modell","Rotatable ALPHA 3D model","Вращаемая 3D-модель ALPHA"],
    modelHelp:["Ziehen zum Drehen. Mausrad oder zwei Finger zum Zoomen. Pfeiltasten drehen, +/− zoomen, Home setzt zurück. Vertikal auf der Seite scrollen.","Drag to rotate. Wheel or pinch to zoom. Arrow keys rotate, +/− zoom, Home resets. Scroll vertically elsewhere on the page.","Перетаскивай для вращения, колесо или два пальца — масштаб. Стрелки вращают, +/− приближают, Home сбрасывает. Страницу можно прокручивать рядом со сценой."],
    modelFallback:["3D-Modell nicht verfügbar. Statisches V3-Porträt angezeigt.","3D model unavailable. Showing the static V3 portrait.","3D-модель недоступна. Показан статичный портрет V3."],
    rotateLeft:["Nach links drehen","Rotate left","Повернуть влево"], rotateRight:["Nach rechts drehen","Rotate right","Повернуть вправо"],rotateUp:["Nach oben drehen","Rotate up","Повернуть вверх"],rotateDown:["Nach unten drehen","Rotate down","Повернуть вниз"],zoomIn:["Vergrößern","Zoom in","Приблизить"],zoomOut:["Verkleinern","Zoom out","Отдалить"],resetModel:["Ansicht zurücksetzen","Reset view","Сбросить вид"],
    companionWindow:["ALPHA-Fenster öffnen","Open ALPHA window","Открыть окно ALPHA"], backDashboard:["Zur Übersicht · Esc","Back to dashboard · Esc","К панели · Esc"], portraitAlt:["ALPHA — statisches Porträt im PS1-Stil mit roter Brille und Lederjacke","ALPHA — static PS1-style portrait with red sunglasses and a leather jacket","ALPHA — статичный портрет в стиле PS1, красные очки и кожаная куртка"],
    linkedMode:["Codex-Gespräch","Codex conversation","Разговор Codex"], localMode:["Separater Life-OS-Chat","Separate Life OS chat","Отдельный чат Life OS"],
    openCodex:["Dasselbe Gespräch in Codex öffnen","Open the same conversation in Codex","Открыть этот разговор в Codex"], older:["Ältere Nachrichten","Older messages","Более ранние сообщения"],
    sourceInfo:["Gespeicherter Verlauf dieses Codex-Gesprächs, regelmäßig aktualisiert. Antworten erfolgen in Codex.","Saved history of this Codex conversation, periodically refreshed. Reply in Codex.","Сохранённая история этого разговора Codex обновляется. Для ответа открой тот же чат в Codex."],
    staleHistory:["Verbindung unterbrochen. Zuletzt gespeicherter Stand:","Disconnected. Last saved history:","Связь прервана. Последняя сохранённая история:"],
    updated:["Aktualisiert","Updated","Обновлено"], copyForCodex:["Für Codex kopieren","Copy for Codex","Скопировать для Codex"],
    handoffReady:["Text kopiert. Öffne dasselbe Gespräch in Codex und füge ihn ein. Noch nicht gesendet.","Text copied. Open the same conversation in Codex and paste it. It has not been sent.","Текст скопирован. Открой этот разговор в Codex и вставь его. Сообщение ещё не отправлено."],
    mirrorMode:["Codex · Verlaufsansicht","Codex · history mirror","Codex · история разговора"],
    writeInCodex:["Antwort für dasselbe Codex-Gespräch vorbereiten","Prepare a reply for the same Codex conversation","Подготовить ответ в тот же разговор Codex"],
    linkedNote:["Keine zweite Sitzung. Der Entwurf wird kopiert, nicht automatisch gesendet.","No second session. Drafts are copied, not sent automatically.","Вторая сессия не запускается. Черновик копируется, но не отправляется автоматически."],
    openInCodexState:["Antworten im ursprünglichen Codex-Gespräch","Reply in the original Codex conversation","Продолжение — в исходном разговоре Codex"],
    conversationPhase:["Zwischenstand","Progress update","Промежуточное сообщение"]
  });
  const t = key => (D[key] || [key, key, key])[li];
  document.documentElement.lang = lang;
  for (const n of document.querySelectorAll("[data-i]")) n.textContent = t(n.dataset.i);
  document.querySelector("h1").textContent = t("greeting");
  const $ = id => document.getElementById(id);
  const make = (tag, text, cls) => { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (cls) n.className = cls; return n; };
  const companionWindow = location.pathname === "/alpha-companion";
  document.body.classList.toggle("companion-window", companionWindow);
  $("avatar").alt=t("portraitAlt");
  $("companion-link").textContent=t(companionWindow?"backDashboard":"companionWindow");
  $("companion-link").href=(companionWindow?"/alpha":"/alpha-companion")+"?lang="+lang;
  if(companionWindow){
    document.title="ALPHA · "+t("conversation");
    $("companion-link").target="_self";
    document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!e.defaultPrevented&&!document.querySelector("dialog[open]")){e.preventDefault();location.href="/alpha?lang="+lang;}});
  }
  const activityOnly = location.pathname === "/alpha-activity";
  document.body.classList.toggle("activity-only", activityOnly);
  if(activityOnly)document.title="ALPHA · "+t("activity");
  let csrf = "", current = null, state = null, lastMessages = "", lastEvents = "", lastSpoken = "", recognition = null, speechPlaying = false;
  let failedId = null, sending = false, refreshFailed = false;
  let sourceMode = null, sourcePage = null, sourceOlder = [], sourceOlderCursor, sourcePoll = 0, draftKey = "alpha-draft", sourceBusy = false;
  try { $("message").value = localStorage.getItem(draftKey) || ""; } catch {}
  $("message").oninput = () => { failedId = null; try { localStorage.setItem(draftKey, $("message").value); } catch {} };
  async function api(url, options = {}) {
    const headers = { ...options.headers };
    if (options.method && options.method !== "GET") Object.assign(headers, {"Content-Type":"application/json", "X-LifeOS-CSRF":csrf});
    const r = await fetch(url, {...options, headers});
    const data = await r.json();
    if (!r.ok) throw new Error(r.status === 401 ? t("loggedOut") : data.error || "HTTP " + r.status);
    return data;
  }
  function voiceList() {
    const select = $("voice-select"), voices = window.speechSynthesis?.getVoices() || [];
    const old = select.value; select.replaceChildren();
    const option = make("option", t("noSystemVoice")); option.value = ""; select.append(option);
    voices.filter(v => /^(ru|de|en)/.test(v.lang)).forEach(v => { const o=make("option",v.name+" · "+v.lang);o.value=v.voiceURI;select.append(o); });
    select.value = old || voices.find(v => v.lang.startsWith("ru"))?.voiceURI || "";
  }
  function speak(text) {
    if (!window.speechSynthesis) { $("chat-error").textContent=t("notVoice"); return; }
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text), v=window.speechSynthesis.getVoices().find(x=>x.voiceURI===$("voice-select").value);
    if(v)u.voice=v;u.lang=v?.lang || "ru-RU";u.rate=1;
    u.onstart=()=>{ speechPlaying=true;$("avatar-stage").classList.add("speaking");$("avatar-state").textContent=t("speaking"); };
    u.onend=u.onerror=()=>{ speechPlaying=false;$("avatar-stage").classList.remove("speaking");if(current)renderMode(); };
    window.speechSynthesis.speak(u);
  }
  $("voice-settings").onclick=()=>{$("voice-panel").hidden=!$("voice-panel").hidden;voiceList();};
  $("test-speech").textContent=["Stimme testen","Test voice","Проверить голос"][li];
  $("test-speech").onclick=()=>speak("Привет, Commander. Я ALPHA. Здесь начинается наша новая база.");
  $("stop-speech").onclick=()=>{window.speechSynthesis?.cancel();speechPlaying=false;$("avatar-stage").classList.remove("speaking");if(current)renderMode();};
  if(window.speechSynthesis){window.speechSynthesis.addEventListener("voiceschanged",voiceList);voiceList();}
  $("dictate").onclick=()=>{
    const R=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!R){$("chat-error").textContent=t("notVoice");return;}
    if(recognition){recognition.stop();return;}
    recognition=new R();recognition.lang="ru-RU";recognition.interimResults=false;
    recognition.onresult=e=>{$("message").value+=($ ("message").value?" ":"")+e.results[0][0].transcript;$("message").oninput();};
    recognition.onerror=e=>{$("chat-error").textContent=e.error==="not-allowed"?t("notVoice"):e.error;};
    recognition.onend=()=>{recognition=null;$("dictate").textContent=t("dictate");};
    recognition.start();$("dictate").textContent=t("listening");
  };
  function renderMessages(data){
    const serial=JSON.stringify(data.messages);if(serial===lastMessages)return;lastMessages=serial;
    const box=$("messages"), follow=box.scrollHeight-box.scrollTop-box.clientHeight<110;box.replaceChildren();
    if(!data.messages.length){const w=make("div",undefined,"welcome");w.append(make("h3",t("welcome")),make("p",t("welcomeText")));for(const k of ["prompt1","prompt2"]){let b=make("button",t(k),"prompt-chip");b.type="button";b.onclick=()=>{$("message").value=t(k);$("message").focus();};w.append(b);}box.append(w);}
    for(const m of data.messages){const a=make("article",undefined,"message "+m.role+(m.phase==="commentary"?" progress":"")+(m.status==="error"?" error":""));a.dataset.messageId=m.id;
      const meta=make("div",undefined,"message-meta");meta.append(make("strong",m.role==="user"?"Commander":"ALPHA"),make("time",m.created_at?new Date(m.created_at).toLocaleTimeString(lang,{hour:"2-digit",minute:"2-digit",timeZone:"Europe/Berlin"}):""));
      a.append(meta,make("div",m.status==="running"?t("thinking"):m.body,"message-body"));
      if(m.role==="assistant"&&m.status==="done"){const tools=make("div",undefined,"message-tools"),b=make("button",t("listen"));b.onclick=()=>speak(m.body);tools.append(b);a.append(tools);if(sourceMode!=="codex"&&$("auto-speak").checked&&lastSpoken!==m.id&&m.id===data.messages.filter(x=>x.role==="assistant"&&x.status==="done").at(-1)?.id){lastSpoken=m.id;speak(m.body);}}
      box.append(a);
    }
    if(follow)box.scrollTop=box.scrollHeight;
    const blocks=data.messages.filter(m=>m.status==="done").flatMap(m=>m.blocks||[]);
    for(const [id,kinds,empty] of [["decisions",["decision"],"noDecisions"],["results",["result","next_action"],"noResults"]]){
      const n=$(id);n.replaceChildren();const rows=blocks.filter(b=>kinds.includes(b.kind)).slice(-8);if(!rows.length)n.append(make("p",t(empty),"empty"));
      for(const b of rows){let item=make("div",undefined,"item");item.append(make("small",t(b.kind==="result"?"reported":"proposed")),make("p",b.body));n.append(item);}
    }
  }
  function renderTasks(){const n=$("tasks");n.replaceChildren();const tasks=(state?.projects||[]).flatMap(p=>(p.tasks||[]).filter(x=>!x.done).map(x=>({...x,project:p.title}))).slice(0,5);
    if(!tasks.length)n.append(make("p",t("noTasks"),"empty"));for(const x of tasks){const item=make("div",undefined,"item");item.append(make("small",x.project),make("strong",x.title));n.append(item);}}
  function renderEvents(data){const serial=JSON.stringify(data.events);if(serial===lastEvents)return;lastEvents=serial;const n=$("events");n.replaceChildren();const events=data.events.slice().reverse();$("event-count").textContent=events.length;
    if(!events.length)n.append(make("p",t("noActivity"),"empty"));for(const e of events.slice(0,activityOnly?150:5)){const item=make("article",undefined,"event");item.append(make("time",new Date(e.time).toLocaleTimeString(lang,{timeZone:"Europe/Berlin"})),make("div",e.title));if(e.detail){let d=make("details");d.append(make("summary",t("details")),make("pre",e.detail));item.append(d);}n.append(item);}}
  function sourceDraftKey(){return sourceMode==="codex"&&current?.linked?"alpha-codex-draft-"+current.linked.thread_id:"alpha-draft";}
  function chooseSource(mode){
    try{localStorage.setItem(draftKey,$("message").value);}catch{}
    sourceMode=mode;draftKey=sourceDraftKey();
    try{$("message").value=localStorage.getItem(draftKey)||"";}catch{$("message").value="";}
    failedId=null;lastMessages="";sourcePoll=0;
    refresh().catch(e=>$("chat-error").textContent=e.message);
  }
  $("codex-mode").textContent=t("linkedMode");$("local-mode").textContent=t("localMode");
  $("codex-mode").onclick=()=>chooseSource("codex");$("local-mode").onclick=()=>chooseSource("local");
  $("older-source").textContent=t("older");
  $("older-source").onclick=async()=>{
    if(sourceBusy||!sourceOlderCursor)return;
    sourceBusy=true;$("older-source").disabled=true;
    try{const page=await api("/api/v1/alpha/codex/history?cursor="+encodeURIComponent(sourceOlderCursor));
      if(page.thread_id!==current?.linked?.thread_id)return;
      const seen=new Set(sourceOlder.map(m=>m.id));
      sourceOlder=[...page.messages.filter(m=>!seen.has(m.id)),...sourceOlder];sourceOlderCursor=page.next_cursor;
      renderLinked();
    }catch(e){$("chat-error").textContent=e.message;}finally{sourceBusy=false;$("older-source").disabled=false;}
  };
  function linkedMessages(){return [...new Map([...sourceOlder,...(sourcePage?.messages||[])].map(m=>[m.id,m])).values()];}
  function renderLinked(){
    if(!sourcePage)return;
    const messages=linkedMessages();
    renderMessages({messages});
    $("source-status").textContent=(sourcePage.stale?t("staleHistory"):t("updated"))+" "+new Date(sourcePage.synced_at).toLocaleTimeString(lang,{timeZone:"Europe/Berlin"})+" · "+sourcePage.title+". "+t("sourceInfo");
    $("older-source").hidden=!sourceOlderCursor;
  }
  function renderMode(){
    const linked=sourceMode==="codex"&&current?.linked;
    $("source-toolbar").hidden=!current?.linked;
    $("codex-mode").classList.toggle("selected",!!linked);$("local-mode").classList.toggle("selected",!linked);
    $("open-codex").href=current?.linked?.open_url||"#";$("open-codex").textContent=t("openCodex");
    $("open-codex").hidden=!linked;$("older-source").hidden=!linked||!sourceOlderCursor;
    if(!linked)$("source-status").textContent=t("separateChat");
    $("send").textContent=t(linked?"copyForCodex":"send");
    document.querySelector('.composer-label').textContent=t(linked?"writeInCodex":"write");
    document.querySelector('.composer-actions .caption').textContent=t(linked?"linkedNote":"separateChat");
    document.querySelector('.composer-context').hidden=!!linked;
    $("cancel").hidden=!!linked||!current?.running;
    $("send").disabled=linked?false:(!!current?.running||sending);
    $("connection").textContent=t(linked?"mirrorMode":current?.codex_installed?"readOnly":"missing");
    $("avatar-state").textContent=t(speechPlaying?"speaking":linked?"openInCodexState":current?.running?"thinking":"ready");
    $("avatar-stage").classList.toggle("thinking",!linked&&!!current?.running);
  }
  async function refresh(){if(document.hidden)return;try{
    const events=await api("/api/v1/alpha/activity");renderEvents(events);
    if(refreshFailed){$("chat-error").textContent="";refreshFailed=false;}
    if(activityOnly){$("connection").textContent=t("activityNote");return;}
    current=await api("/api/v1/alpha/state");
    if(sourceMode===null){sourceMode=current.linked?"codex":"local";draftKey=sourceDraftKey();try{$("message").value=localStorage.getItem(draftKey)||"";}catch{}}
    if(sourceMode==="codex"&&current.linked){
      if(!sourceBusy&&Date.now()-sourcePoll>4500){sourceBusy=true;try{
        const page=await api("/api/v1/alpha/codex/history");
        if(page.thread_id===current.linked.thread_id){
          if(sourcePage&&sourcePage.thread_id!==page.thread_id){sourceOlder=[];sourceOlderCursor=undefined;}
          if(sourcePage?.thread_id===page.thread_id)sourceOlder=linkedMessages();
          if(sourceOlderCursor===undefined)sourceOlderCursor=page.next_cursor;
          sourcePage=page;sourcePoll=Date.now();
        }
      }finally{sourceBusy=false;}}
      renderLinked();
    }else renderMessages(current);
    $("connection").textContent=t(current.codex_installed?"readOnly":"missing");$("mode").textContent=sourceMode==="codex"?t("sourceInfo"):t("saved");$("avatar-state").textContent=t(current.running?"thinking":"ready");
    $("avatar-stage").classList.toggle("thinking",!!current.running);$("current-work").textContent=current.running?t("thinking"):(events.events.at(-1)?.title||t("ready"));$("cancel").hidden=!current.running;$("send").disabled=!!current.running||sending;
    renderMode();
  }catch(e){refreshFailed=true;$("chat-error").textContent=e.message;$("connection").textContent=t("offline");}}
  $("composer").onsubmit=async e=>{e.preventDefault();const text=$("message").value.trim();
    if(sourceMode==="codex"&&current?.linked){
      if(!text)return;
      try{await navigator.clipboard.writeText(text);$("chat-error").textContent=t("handoffReady");}
      catch{$("chat-error").textContent=t("openCodex")+" · "+t("linkedNote");}
      return;
    }
    if(!text||sending||current?.running)return;
    sending=true;$("send").disabled=true;$("chat-error").textContent="";failedId=failedId||crypto.randomUUID();
    try{await api("/api/v1/alpha/messages",{method:"POST",body:JSON.stringify({id:failedId,body:text,include_context:$("include-context").checked,date:new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Berlin"}).format(new Date())})});$("message").value="";try{localStorage.removeItem(draftKey);}catch{}failedId=null;await refresh();}
    catch(err){$("chat-error").textContent=err.message;}finally{sending=false;$("send").disabled=!!current?.running;}};
  $("message").onkeydown=e=>{if(e.key==="Enter"&&(e.metaKey||e.ctrlKey)){e.preventDefault();$("composer").requestSubmit();}};
  $("cancel").onclick=async()=>{if(current?.running){await api("/api/v1/alpha/runs/"+encodeURIComponent(current.running)+"/cancel",{method:"POST",body:"{}"});await refresh();}};
  $("context-preview").onclick=()=>{$("context-text").textContent=JSON.stringify(state,null,2);$("context-dialog").showModal();};$("close-context").onclick=()=>$("context-dialog").close();
  $("export-chat").onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(sourceMode==="codex"?{...sourcePage,messages:linkedMessages()}:current,null,2)],{type:"application/json"}));let a=make("a");a.href=url;a.download="alpha-conversation.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
  $("documents-title").textContent=["ALPHA-Kontext","ALPHA context","База ALPHA"][li];
  $("close-document").textContent=t("close");
  $("close-document").onclick=()=>$("document-dialog").close();
  async function loadDocuments(){
    const data=await api("/api/v1/alpha/context");
    for(const doc of data.documents){const b=make("button",doc.title,"document-link");b.onclick=async()=>{
      try{const item=await api("/api/v1/alpha/context/"+encodeURIComponent(doc.id));$("document-title").textContent=item.title;$("document-path").textContent=item.path;$("document-text").textContent=item.body;$("document-dialog").showModal();}
      catch(e){$("chat-error").textContent=e.message;}
    };$("documents").append(b);}
  }
  async function setupAvatar3D(){
    if(!companionWindow)return;
    const canvas=$("avatar-canvas"),stage=$("avatar-stage"),tools=$("avatar-tools"),status=$("avatar-model-status");
    let model=null,observer=null,drag=null,pinch=null;const points=new Map();
    canvas.setAttribute("aria-label",t("modelLabel"));$("avatar-help").textContent=t("modelHelp");
    const controls=[["avatar-left","rotateLeft",()=>model.rotate(-.15,0)],["avatar-right","rotateRight",()=>model.rotate(.15,0)],["avatar-up","rotateUp",()=>model.rotate(0,-.12)],["avatar-down","rotateDown",()=>model.rotate(0,.12)],["avatar-zoom-in","zoomIn",()=>model.zoom(.12)],["avatar-zoom-out","zoomOut",()=>model.zoom(-.12)],["avatar-reset","resetModel",()=>model.reset()]];
    function fallback(){
      observer?.disconnect();observer=null;try{model?.destroy();}catch{}model=null;
      canvas.hidden=true;canvas.setAttribute("aria-busy","false");tools.hidden=true;stage.classList.remove("has-3d");$("avatar").hidden=false;
      status.hidden=false;status.textContent=t("modelFallback");
    }
    function change(action){if(!model)return;try{action();}catch{fallback();}}
    for(const[id,label,action]of controls){$(id).setAttribute("aria-label",t(label));if(id==="avatar-reset")$(id).textContent=t(label);$(id).onclick=()=>change(action);}
    try{
      if(!window.AlphaAvatar3D?.create)throw new Error("missing renderer");
      status.hidden=false;status.textContent=t("modelLoading");canvas.setAttribute("aria-busy","true");
      canvas.hidden=false;model=window.AlphaAvatar3D.create(canvas,{url:"/alpha-avatar.glb"});
      if(!model||!["rotate","zoom","reset","resize","destroy"].every(k=>typeof model[k]==="function"))throw new Error("invalid renderer");
      await model.ready;canvas.setAttribute("aria-busy","false");
      stage.classList.add("has-3d");$("avatar").hidden=true;tools.hidden=false;status.hidden=true;model.resize();
    }catch{fallback();return;}
    canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();fallback();});
    const distance=()=>{const[a,b]=[...points.values()];return Math.hypot(a.x-b.x,a.y-b.y);};
    canvas.addEventListener("pointerdown",e=>{
      if(e.pointerType==="mouse"&&e.button!==0)return;
      points.set(e.pointerId,{x:e.clientX,y:e.clientY});
      if(points.size===2){pinch=distance();drag=null;}
      else if(points.size===1)drag={id:e.pointerId,x:e.clientX,y:e.clientY};
      try{canvas.setPointerCapture(e.pointerId);}catch{}
    });
    canvas.addEventListener("pointermove",e=>{
      if(!points.has(e.pointerId)||!model)return;
      points.set(e.pointerId,{x:e.clientX,y:e.clientY});
      if(points.size===2){const next=distance();if(pinch>0&&next>0)change(()=>model.zoom(Math.max(-.2,Math.min(.2,Math.log(next/pinch)))));pinch=next;if(e.cancelable)e.preventDefault();return;}
      if(!drag||drag.id!==e.pointerId)return;
      const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
      // pan-y keeps native vertical page scrolling; one-finger horizontal gestures rotate.
      if(e.pointerType==="touch"&&Math.abs(dy)>Math.abs(dx))return;
      change(()=>model.rotate(dx*.009,dy*.009));drag={id:e.pointerId,x:e.clientX,y:e.clientY};
    });
    const release=e=>{points.delete(e.pointerId);drag=null;pinch=null;if(points.size===1){const[id,p]=[...points][0];drag={id,x:p.x,y:p.y};}};
    for(const name of ["pointerup","pointercancel","lostpointercapture"])canvas.addEventListener(name,release);
    canvas.addEventListener("wheel",e=>{if(!model)return;e.preventDefault();change(()=>model.zoom(Math.max(-.15,Math.min(.15,-e.deltaY*.001))));},{passive:false});
    canvas.addEventListener("keydown",e=>{const actions={ArrowLeft:()=>model.rotate(-.15,0),ArrowRight:()=>model.rotate(.15,0),ArrowUp:()=>model.rotate(0,-.12),ArrowDown:()=>model.rotate(0,.12),"+":()=>model.zoom(.12),"=":()=>model.zoom(.12),"-":()=>model.zoom(-.12),Home:()=>model.reset()};if(actions[e.key]){e.preventDefault();change(actions[e.key]);}});
    const resize=()=>change(()=>model.resize());
    if(window.ResizeObserver){observer=new window.ResizeObserver(resize);observer.observe(stage);}else window.addEventListener("resize",resize);
    window.addEventListener("pagehide",e=>{if(e.persisted)return;observer?.disconnect();if(!window.ResizeObserver)window.removeEventListener("resize",resize);model?.destroy();model=null;});
  }
  async function boot(){try{let auth=await api("/auth/status");if(!auth.authenticated){$("chat-error").textContent=t("loggedOut");let a=make("a",t("loggedOut"));a.href="/?view=alpha";a.target="_top";$("messages").append(a);return;}csrf=auth.csrf;
    if(!activityOnly){state=await api("/api/v1/state");renderTasks();await loadDocuments();}
    await refresh();setupAvatar3D();if(companionWindow)$("message").focus({preventScroll:true});setInterval(refresh,1800);
  }catch(e){$("chat-error").textContent=e.message;}}
  document.addEventListener("visibilitychange",()=>{if(!document.hidden){sourcePoll=0;refresh();}});
  boot();
})();

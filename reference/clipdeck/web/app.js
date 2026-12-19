"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const el = (tag, text, cls) => {const e=document.createElement(tag); if(text!=null)e.textContent=text;if(cls)e.className=cls;return e;};
  const radios = [...document.querySelectorAll('input[name=loop]')];
  const mainV=$("mainVideo"), lowerV=$("lowerVideo");
  const state={main:null,lower:null,loop:"neon",mainPlayable:false,lowerPlayable:false,lowerKey:"",lowerFailed:false,auditioning:false,uploading:{main:false,lower:false},health:false,maxClip:600,maxUpload:8*1024**3,clips:[],selected:new Set(),analysis:false,submitting:false,clearing:false,activeJobs:0,reviewing:false,position:0};
  const pause = () => {state.reviewing=false; state.auditioning=false; mainV.pause();lowerV.pause();updateAudition();};
  const clamp=(n,lo,hi)=>Math.min(hi,Math.max(lo,n));
  const pct=(n)=>Number.isFinite(Number(n))?Math.round(clamp(Number(n),0,100)):0;
  const stamp=(sec,dec=false)=>{sec=Math.max(0,Number(sec)||0);const n=Math.floor(sec),m=Math.floor(n/60),s=String(n%60).padStart(2,"0"),h=Math.floor(m/60);return (h?h+":"+String(m%60).padStart(2,"0"):m)+":"+s+(dec?"."+String(Math.floor((sec-n)*100+.00001)).padStart(2,"0"):"");};
  const message=(id,text,bad=false)=>{const a=$(id);a.textContent=text||"";a.classList.toggle("bad",bad);};
  const payload=(o)=>({method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(o)});
  async function api(url, opts) {
    let resp; try{resp=await fetch(url,opts);}catch{throw Error("Нет связи с локальной студией. Проверь, открыто ли окно запуска.");}
    let body;try{body=await resp.json();}catch{throw Error("Сервер не вернул данные (HTTP "+resp.status+").");}
    if(!resp.ok)throw Error(body.error||("Ошибка HTTP "+resp.status));
    return body;
  }
  function loadPrefs(){
    try{const p=JSON.parse(localStorage.getItem("clipdeck-settings-v1")||"{}");
      if(["neon","orbit","tiles"].includes(p.loop))state.loop=p.loop;
      if(Number.isInteger(p.split)&&p.split>=45&&p.split<=75)$("split").value=p.split;
      if(["cover","contain"].includes(p.framing))$("framing").value=p.framing;
    }catch{}
  }
  function prefs(){try{localStorage.setItem("clipdeck-settings-v1",JSON.stringify({loop:state.loop,split:Number($("split").value),framing:$("framing").value}));}catch{}}
  function composition(){
    const split=$("split").value+"%";$("phone").style.setProperty("--split",split);$("splitOut").value=split;mainV.style.objectFit=$("framing").value;
    radios.forEach(r=>r.checked=!state.lower&&r.value===state.loop);
    const sketch=$("loopSketch");sketch.className="sketch "+(state.lower?"":state.loop);
    const key=state.lower?state.lower.url:"/api/loops/"+state.loop;
    if(state.health&&key!==state.lowerKey){
      state.lowerKey=key;state.lowerPlayable=false;state.lowerFailed=false;state.auditioning=false;
      lowerV.pause();lowerV.src=key;lowerV.load();
    }
    sketch.firstElementChild.textContent=state.lowerFailed?(state.lower?"ВИДЕО БЕЗ ПРЕДПРОСМОТРА":"ЭСКИЗ · ПРЕВЬЮ НЕДОСТУПНО"):(state.health?"ПОДГОТОВКА ПРЕВЬЮ…":"ЭСКИЗ ПЕТЛИ");
    sketch.hidden=state.lowerPlayable;lowerV.hidden=!sketch.hidden;updateAudition();
  }
  function updateAudition(){
    $("audition").disabled=!state.lowerPlayable||!mainV.paused;
    $("audition").textContent=state.auditioning?"Ⅱ Остановить петлю":"▶ Посмотреть петлю";
  }
  $("audition").onclick=async()=>{if(!mainV.paused||!state.lowerPlayable)return;
    if(state.auditioning){lowerV.pause();state.auditioning=false;syncLower(true);}
    else{try{await lowerV.play();state.auditioning=true;}catch{message("lowerMessage","Браузер не смог воспроизвести петлю.",true);}}
    updateAudition();
  };
  function range(){
    const a=$("start").valueAsNumber,b=$("end").valueAsNumber;
    let err=""; if(state.main){
      if(!Number.isFinite(a)||!Number.isFinite(b))err="Введи начало и конец в секундах.";
      else if(a<0||b<=a||b>state.main.duration+0.00001)err="Начало должно быть раньше конца, а обе границы внутри записи.";
      else if(b-a<1/30-1e-8)err="Отрезок должен длиться хотя бы один кадр (0,034 секунды).";
      else if(b-a>state.maxClip+.00001)err="Максимальная длина одного клипа: "+state.maxClip+" сек.";
    }return {a,b,err};
  }
  function sync(){
    const ready=!!state.main&&state.health&&!state.clearing, busy=state.uploading.main||state.uploading.lower||state.clearing;
    const {a,b,err}=range();message("rangeMessage",err,true);const can=ready&&!busy&&!err;
    ["start","end","markStart","markEnd","scrub"].forEach(id=>$(id).disabled=!ready||busy);
    $("review").disabled=!can||!state.mainPlayable;$("play").disabled=!ready||busy||!state.mainPlayable;
    $("suggest").disabled=!ready||busy||state.analysis;$("exportOne").disabled=!can||state.submitting;
    $("exportAll").disabled=!ready||busy||state.submitting||state.analysis||!state.selected.size;
    $("exportAll").textContent="Экспортировать выбранные ("+state.selected.size+")";
    $("mainFile").disabled=!state.health||busy;$("lowerFile").disabled=!state.health||busy;
    $("removeLower").hidden=!state.lower;$("removeLower").disabled=busy;radios.forEach(r=>r.disabled=busy);
    $("clear").disabled=!state.health||busy||state.analysis||state.submitting||state.activeJobs>0;
    $("exportInfo").textContent=state.main?(err?"Исправь границы отрезка.":stamp(b-a,true)+" · 1080 × 1920 · "+(state.main.has_audio?"звук исходника":"без звука")):"Выбери исходник, чтобы начать.";
  }
  function setPosition(t,seek=true){
    if(!state.main)return;state.position=clamp(Number(t)||0,0,state.main.duration);$("scrub").value=state.position;$("time").value=stamp(state.position,true);
    if(seek&&state.mainPlayable){try{mainV.currentTime=state.position;}catch{}}
    if(seek)syncLower(true);
  }
  function syncLower(force=false){
    if(!state.lowerPlayable||!lowerV.duration)return;
    const target=Math.max(0,state.position-($("start").valueAsNumber||0))%lowerV.duration;
    if(force||Math.abs(lowerV.currentTime-target)>.28){try{lowerV.currentTime=target;}catch{}}
  }
  function drawMain(){
    const m=state.main;mainV.hidden=!m||!state.mainPlayable;$("emptyVideo").hidden=!mainV.hidden;
    $("emptyCaption").textContent=m?"НЕТ КАДРА В БРАУЗЕРЕ":"ВЕРХНИЙ ЭКРАН";
    $("previewHint").textContent=m&&!state.mainPlayable?"Если браузер не читает кодек, границы и экспорт по-прежнему доступны.":"Проверь композицию здесь, а готовый MP4 скачай перед публикацией.";
  }
  function renderFile(kind,info){
    if(kind==="main"){
      pause();state.main=info;state.mainPlayable=false;state.clips=[];state.selected.clear();$("candidates").replaceChildren();$("exportAll").hidden=true;message("suggestMessage","");
      $("sourceName").textContent=info.name;$("sourceMeta").textContent=info.width+" × "+info.height+" · "+stamp(info.duration,true)+" · "+(info.has_audio?"со звуком":"без звука");
      $("start").value=0;$("end").value=Math.min(30,info.duration);$("start").max=$("end").max=$("scrub").max=info.duration;setPosition(0,false);
      drawMain();mainV.src=info.url;mainV.load();
    }else{
      lowerV.pause();state.lower=info;state.lowerPlayable=false;$("lowerName").textContent=info.name;
      $("lowerMeta").textContent=info.width+" × "+info.height+" · "+stamp(info.duration,true)+" · звук отключён";
      composition();
    }sync();
  }
  function upload(file,kind){
    if(!file||!state.health||state.uploading.main||state.uploading.lower||state.clearing)return;
    const msg=kind+"Message";if(!file.size||file.size>state.maxUpload){message(msg,"Выбери непустой файл не больше "+Math.round(state.maxUpload/1024**3)+" ГБ.",true);return;}
    state.uploading[kind]=true;sync();message(msg,"Импорт на этом компьютере: 0%…");const x=new XMLHttpRequest();
    const done=()=>{state.uploading[kind]=false;$(kind+"File").value="";sync();};
    x.open("POST","/api/media?kind="+kind+"&name="+encodeURIComponent(file.name));
    x.upload.onprogress=e=>{if(e.lengthComputable){const p=pct(100*e.loaded/e.total);message(msg,p===100?"Файл получен. Проверка видео…":"Импорт на этом компьютере: "+p+"%…");}};
    x.onload=()=>{try{let info;try{info=JSON.parse(x.responseText);}catch{throw Error("Не удалось прочитать ответ сервера (HTTP "+x.status+").");}
      if(x.status<200||x.status>=300)throw Error(info.error||"Ошибка импорта.");renderFile(kind,info);message(msg,"Готово: файл в студии.");}
      catch(e){message(msg,e.message,true);}finally{done();}};
    x.onerror=x.onabort=()=>{message(msg,"Импорт прервался. Проверь локальный сервер и повтори.",true);done();};x.send(file);
  }
  [["main","dropMain"],["lower","dropLower"]].forEach(([kind,id])=>{
    $(kind+"File").addEventListener("change",e=>upload(e.target.files[0],kind));const drop=$(id);
    drop.ondragover=e=>{e.preventDefault();drop.classList.add("drag");};drop.ondragleave=e=>{if(!drop.contains(e.relatedTarget))drop.classList.remove("drag");};
    drop.ondrop=e=>{e.preventDefault();drop.classList.remove("drag");upload(e.dataTransfer.files[0],kind);};
  });
  document.addEventListener("dragover",e=>{if(e.dataTransfer.types.includes("Files"))e.preventDefault();});
  document.addEventListener("drop",e=>{if(e.dataTransfer.types.includes("Files"))e.preventDefault();});
  function resetLower(){
    state.lower=null;state.lowerPlayable=false;lowerV.pause();
    $("lowerName").textContent="Своя залипалка";$("lowerMeta").textContent="Перетащи видео или выбери файл. Короткий ролик повторится.";message("lowerMessage","");composition();sync();
  }
  $("removeLower").onclick=resetLower;
  radios.forEach(r=>r.onchange=()=>{state.loop=r.value;if(state.lower)resetLower();composition();prefs();});
  $("split").oninput=$("framing").onchange=()=>{composition();prefs();};
  ["start","end"].forEach(id=>$(id).oninput=()=>{state.reviewing=false;syncLower(true);sync();});
  function mark(id){$(id).value=Math.floor(state.position*100)/100;state.reviewing=false;syncLower(true);sync();}
  $("markStart").onclick=()=>mark("start");$("markEnd").onclick=()=>mark("end");
  $("scrub").oninput=e=>{state.reviewing=false;setPosition(e.target.value);};
  mainV.onloadeddata=()=>{if(!state.main)return;state.mainPlayable=true;drawMain();sync();};
  lowerV.onloadeddata=()=>{if(!state.lowerKey||new URL(state.lowerKey,location.href).href!==lowerV.currentSrc||lowerV.readyState<2)return;state.lowerPlayable=true;composition();syncLower(true);if(!mainV.paused)lowerV.play().catch(()=>{});};
  mainV.onerror=()=>{if(!state.main)return;state.mainPlayable=false;pause();drawMain();sync();};
  lowerV.onerror=()=>{if(!state.lowerKey||new URL(state.lowerKey,location.href).href!==lowerV.currentSrc||!lowerV.error)return;
    state.lowerPlayable=false;state.lowerFailed=true;composition();
    if(state.lower)message("lowerMessage","Этот кодек не воспроизводится в браузере. Экспорт нижнего видео доступен.");};
  mainV.onplay=()=>{state.auditioning=false;updateAudition();$("play").textContent="Ⅱ";$("play").setAttribute("aria-label","Пауза");syncLower(true);if(state.lowerPlayable)lowerV.play().catch(()=>{});};
  mainV.onpause=()=>{$("play").textContent="▶";$("play").setAttribute("aria-label","Воспроизвести");lowerV.pause();updateAudition();};
  mainV.ontimeupdate=()=>{if(!state.main||!state.mainPlayable)return;
    const {b}=range();if(state.reviewing&&mainV.currentTime>=b){pause();setPosition(b);return;}setPosition(mainV.currentTime,false);if(!mainV.paused)syncLower();};
  const play=()=>mainV.play().catch(()=>{state.reviewing=false;message("mainMessage","Браузер не смог запустить видео. Можно экспортировать по таймкодам.",true);});
  $("play").onclick=()=>{if(mainV.paused){state.reviewing=false;play();}else pause();};
  $("review").onclick=()=>{const {a,err}=range();if(err)return;setPosition(a);state.reviewing=true;play();};
  function showClips(){
    const list=$("candidates");list.replaceChildren();state.clips.forEach((clip,i)=>{
      const li=el("li"),info=el("div"),pick=el("input"),btn=el("button","В монтаж","soft");
      pick.type="checkbox";pick.checked=state.selected.has(i);pick.setAttribute("aria-label","В пакет: момент "+(i+1));pick.onchange=()=>{if(pick.checked)state.selected.add(i);else state.selected.delete(i);sync();};
      info.append(el("b",(i+1)+". "+stamp(clip.start,true)+" – "+stamp(clip.end,true)),el("small",clip.label));btn.type="button";btn.setAttribute("aria-label","В монтаж: момент "+(i+1));
      btn.onclick=()=>{pause();$("start").value=clip.start;$("end").value=clip.end;setPosition(clip.start);sync();message("suggestMessage","В монтаже момент "+(i+1)+". Границы можно изменить.");};li.append(pick,info,btn);list.append(li);
    });$("exportAll").hidden=!state.clips.length;sync();
  }
  $("suggest").onclick=async()=>{
    if(!state.main||state.analysis)return;const m=state.main,length=$("clipLength").valueAsNumber,count=$("clipCount").valueAsNumber;
    if(!Number.isInteger(length)||!Number.isInteger(count)||length<1||length>300||count<1||count>10){message("suggestMessage","Длина: 1–300 секунд. Количество: целое число от 1 до 10.",true);return;}
    state.analysis=true;state.clips=[];state.selected.clear();showClips();sync();message("suggestMessage","Анализирую запись. Для длинного стрима понадобится время…");
    try{const data=await api("/api/highlights",payload({media_id:m.id,length,count}));if(state.main===m){state.clips=data.clips;state.selected=new Set(state.clips.map((_,i)=>i));showClips();message("suggestMessage","Найдено: "+state.clips.length+". Сними галочки с ненужных. «В монтаж» открывает момент для правки.");}}
    catch(e){if(state.main===m)message("suggestMessage",e.message,true);}finally{state.analysis=false;sync();}
  };
  const delay=ms=>new Promise(r=>setTimeout(r,ms));
  function options(){return {media_id:state.main.id,lower_id:state.lower?.id||null,split:Number($("split").value)/100,framing:$("framing").value,loop:state.loop};}
  function jobCard(id,title){
    const li=el("li"),head=el("strong",title),status=el("small","В очереди"),progress=el("progress");
    progress.max=100;progress.value=0;progress.setAttribute("aria-label","Прогресс экспорта");li.append(head,status,progress);$("jobs").prepend(li);
    async function watch(){
      state.activeJobs++;sync();let failures=0;
      try{for(;;){let j;try{j=await api("/api/jobs/"+encodeURIComponent(id));failures=0;}catch(e){if(++failures>=3)throw e;status.textContent="Восстанавливаю связь…";await delay(850);continue;}
        progress.value=pct(j.progress);
        if(j.status==="done"){status.textContent="Готово · MP4";progress.value=100;const a=el("a","Скачать MP4 ↓");a.href="/api/jobs/"+encodeURIComponent(id)+"/download";a.download="";li.append(a);return true;}
        if(j.status==="error"){status.className="bad";status.textContent=j.error||"Не удалось собрать клип.";progress.hidden=true;return false;}
        if(j.status!=="queued"&&j.status!=="running")throw Error("Неизвестный статус задачи.");
        status.textContent=j.status==="queued"?"В очереди":"Собираю · "+pct(j.progress)+"%";await delay(750);
      }}catch(e){status.className="bad";status.textContent=e.message;const retry=el("button","Обновить статус","soft");retry.onclick=()=>{retry.remove();status.className="";watch();};li.append(retry);return false;}
      finally{state.activeJobs--;sync();}
    }return watch();
  }
  async function submit(clips,batch=false){
    if(state.submitting||!state.main||!clips.length)return;
    const common=options(),source=state.main.name;state.submitting=true;sync();let n=0,ok=0;
    try{for(const clip of clips){
      message("jobMessage",batch?"Подборка: ставлю "+(n+1)+" из "+clips.length+". Не закрывай эту вкладку.":"Ставлю клип в очередь…");
      const data=await api("/api/jobs",payload({...common,start:clip.start,end:clip.end}));n++;
      const watching=jobCard(data.id,stamp(clip.start,true)+" – "+stamp(clip.end,true)+" · "+source);
      if(batch){if(await watching)ok++;} // sequential: never overfill the local worker queue
    }message("jobMessage",batch?"Подборка обработана. Готово: "+ok+" из "+clips.length+".":"Задача создана. Здесь появится MP4.");}
    catch(e){message("jobMessage",(batch?"Поставлено "+n+" из "+clips.length+". ":"")+e.message,true);}finally{state.submitting=false;sync();}
  }
  $("exportOne").onclick=()=>{const {a,b,err}=range();if(!err)submit([{start:a,end:b}]);};$("exportAll").onclick=()=>submit(state.clips.filter((_,i)=>state.selected.has(i)),true);
  $("clear").onclick=async()=>{if(!window.confirm("Удалить импортированные копии и готовые клипы этой сессии? Оригиналы на компьютере останутся. Сначала скачай нужные MP4."))return;
    pause();state.clearing=true;sync();try{await api("/api/clear",payload({}));window.location.reload();}catch(e){state.clearing=false;sync();message("jobMessage",e.message,true);}};
  async function health(){try{const h=await api("/api/health");state.health=!!(h.ok&&h.ffmpeg);if(h.max_clip)state.maxClip=h.max_clip;if(h.max_upload)state.maxUpload=h.max_upload;
      $("health").textContent=state.health?"● Движок готов":"Нужен FFmpeg";$("health").className=state.health?"status ok":"status fail";
      if(!state.health)message("mainMessage","Нужны FFmpeg и ffprobe. Установи их по инструкции и перезапусти студию.",true);
    }catch(e){$("health").textContent="Сервер недоступен";$("health").className="status fail";message("mainMessage",e.message,true);}finally{composition();sync();}}
  loadPrefs();composition();sync();health();
})();

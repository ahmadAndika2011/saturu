(function(){
  var form=document.getElementById('composer'),input=document.getElementById('question'),
      send=document.getElementById('send'),list=document.getElementById('messages'),
      again=document.getElementById('again'),session=null;
  function add(kind,text,title){
    var el=document.createElement('div');
    el.className='msg '+kind;
    el.textContent=text;
    if(title){
      var head=document.createElement('span');
      head.className='topic';
      head.textContent=title;
      el.prepend(head);
    }
    list.appendChild(el);
    list.scrollTop=list.scrollHeight;
    return el;
  }
  // session set: the box takes an answer. Not set: it takes a new question.
  function setSession(id){
    session=id;
    again.hidden=!id;
    input.placeholder=id?'Type your answer...':'Type your question...';
    input.maxLength=id?100:250;
  }
  function showTechnique(data){
    setSession(data.id);
    add('bot',data.technique,data.topic+' · Technique '+data.step+' of '+data.total);
  }
  async function post(url,body){
    var res=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    if(!res.ok){var err=new Error(res.status);err.status=res.status;throw err}
    return res.json();
  }
  again.addEventListener('click',function(){
    setSession(null);
    add('bot','Type a new question.');
    input.focus();
  });
  form.addEventListener('submit',async function(e){
    e.preventDefault();
    var text=input.value.trim();
    if(!text||send.disabled)return;
    add('user',text);
    input.value='';
    send.disabled=again.disabled=true;
    var wait=add('bot',session?'Checking...':'Thinking...');
    try{
      if(!session){
        var first=await post('/api/ask',{question:text});
        wait.remove();
        showTechnique(first);
      }else{
        var data=await post('/api/check',{id:session,answer:text});
        wait.remove();
        if(data.correct)add('bot','Correct!');
        else if(data.answer===undefined)add('bot','Not the same. Try again.');
        else add('bot','Not the same. The answer is '+data.answer+'.');
        if(data.done){
          setSession(null);
          add('bot','Finished. Ask another question.');
        }else if(data.next){
          showTechnique(data.next);
        }
      }
    }catch(err){
      if(err.status===404)setSession(null);
      wait.textContent=err.status===404?'Please type your question again.':'Something went wrong. Please try again.';
    }
    send.disabled=again.disabled=false;
    list.scrollTop=list.scrollHeight;
  });
  input.addEventListener('keydown',function(e){
    if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();form.requestSubmit()}
  });
})();

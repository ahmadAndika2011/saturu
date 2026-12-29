(function(){
  var form=document.getElementById('composer'),input=document.getElementById('question'),
      send=document.getElementById('send'),list=document.getElementById('messages');
  function add(kind,text){
    var el=document.createElement('div');
    el.className='msg '+kind;
    el.textContent=text;
    list.appendChild(el);
    list.scrollTop=list.scrollHeight;
    return el;
  }
  form.addEventListener('submit',async function(e){
    e.preventDefault();
    var question=input.value.trim();
    if(!question||send.disabled)return;
    add('user',question);
    input.value='';
    send.disabled=true;
    var reply=add('bot','Thinking...');
    try{
      var res=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:question})});
      if(!res.ok)throw new Error(res.status);
      var data=await res.json();
      var topic=document.createElement('span');
      topic.className='topic';
      topic.textContent=data.topic;
      reply.textContent=data.answer||'Sorry, I could not answer that.';
      reply.prepend(topic);
    }catch(err){
      reply.textContent='Something went wrong. Please try again.';
    }
    send.disabled=false;
    list.scrollTop=list.scrollHeight;
  });
  input.addEventListener('keydown',function(e){
    if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();form.requestSubmit()}
  });
})();

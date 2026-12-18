$code=@'
const timer=setInterval(async()=>{
 try {console.log((await fetch('http://127.0.0.1:3000/demo-503')).status)}
 catch(e){console.error(e.message)}
},500);
setTimeout(()=>clearInterval(timer),210000);
'@
$code | kubectl -n bookstore exec -i deployment/backend -- node -

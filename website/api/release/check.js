module.exports = async function(req,res) {
  res.setHeader('Cache-Control','no-store');
  if(req.method !== 'POST') return res.status(405).json({status:'INVALID_REQUEST'});
  const b=req.body;
  if(!b || typeof b !== 'object' || Object.keys(b).length !== 1 || !['complete','missing-acceptance'].includes(b.fixture_id)) return res.status(400).json({status:'INVALID_REQUEST'});
  try {
    const headers={'Content-Type':'application/json'};
    if(process.env.PAYGOD_GATEWAY_TOKEN) headers.Authorization='Bearer '+process.env.PAYGOD_GATEWAY_TOKEN;
    const r=await fetch('https://paygod-release-api.onrender.com/api/release/check',{method:'POST',headers,body:JSON.stringify({fixture_id:b.fixture_id}),signal:AbortSignal.timeout(25000),redirect:'error'});
    if(!r.ok) throw Error('upstream');
    const data=await r.json();
    if(data.authority!=='NONE'||data.settlement!=='NOT_EVALUATED'||data.status!==(b.fixture_id==='complete'?'RESEARCH_DENY':'WITHHELD_NOT_RUN')) throw Error('unexpected response');
    return res.status(200).json(data);
  } catch { return res.status(503).json({status:'UNAVAILABLE',receipt:null,authority:'NONE',settlement:'NOT_EVALUATED'}); }
};

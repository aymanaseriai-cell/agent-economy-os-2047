// Review-only ASCII fixture for reading an x402 v2 HTTP 402 PAYMENT-REQUIRED header.
// No HTTP listener, signer, facilitator, network connection, or usable asset/recipient.
// Never treat recognition as payment, authorization to proceed, or full x402 compatibility.
// https://github.com/coinbase/x402/blob/main/specs/x402-specification-v2.md
function fixtureX402() {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
  const resource = "https://checkout.invalid/buyer-gate/fictional-report";
  const recipient = "0x0000000000000000000000000000000000000000";
  const fakeAsset = "0x0000000000000000000000000000000000000001";
  const network = "eip155:84532";
  const cap = 5000000n;
  const quote = {x402Version:2,resource:{url:resource,description:"Synthetic Buyer Gate fixture"},accepts:[{scheme:"exact",network,amount:"5000000",asset:fakeAsset,payTo:recipient,maxTimeoutSeconds:60,extra:{}}]};
  function pack(value) {
    const s=JSON.stringify(value);
    let out="";
    for(let k=0;k<s.length;k+=3){
      const a=s.charCodeAt(k), b=s.charCodeAt(k+1), c=s.charCodeAt(k+2);
      out+=alphabet[a>>2]+alphabet[((a&3)<<4)|((b||0)>>4)];
      out+=Number.isNaN(b)?"=":alphabet[((b&15)<<2)|((c||0)>>6)];
      out+=Number.isNaN(c)?"=":alphabet[c&63];
    }
    return out;
  }
  function inspect(status, header) {
    if (status!==402 || typeof header!=="string" || !header || header.length>4096 || !/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(header)) return "REJECT";
    try {
      let decoded="";
      for(let i=0;i<header.length;i+=4) {
        const [a,b,c,d]=[...header.slice(i,i+4)].map(ch=>alphabet.indexOf(ch));
        decoded+=String.fromCharCode((a<<2)|(b>>4));
        if(c!==-1)decoded+=String.fromCharCode(((b&15)<<4)|(c>>2));
        if(d!==-1)decoded+=String.fromCharCode(((c&3)<<6)|d);
      }
      const data=JSON.parse(decoded), v=data.accepts?.[0];
      if(data.x402Version!==2 || data.resource?.url!==resource || !Array.isArray(data.accepts) || data.accepts.length!==1 ||
        v?.scheme!=="exact" || v.network!==network || v.asset!==fakeAsset || v.payTo!==recipient ||
        typeof v.amount!=="string" || !/^[1-9][0-9]{0,7}$/.test(v.amount) || BigInt(v.amount)>cap ||
        !Number.isSafeInteger(v.maxTimeoutSeconds) || v.maxTimeoutSeconds<1 || v.maxTimeoutSeconds>60) return "REJECT";
      return "RECOGNIZED_FIXTURE_ONLY";
    } catch { return "REJECT"; }
  }
  const option = (o) => ({...quote,accepts:[{...quote.accepts[0],...o}]});
  const cases=[
    [402,pack(quote),"RECOGNIZED_FIXTURE_ONLY"],
    [404,pack(quote),"REJECT"],
    [402,"not_base64","REJECT"],
    [402,pack(option({network:"eip155:8453"})),"REJECT"],
    [402,pack(option({amount:"5000001"})),"REJECT"],
    [402,pack(option({payTo:fakeAsset})),"REJECT"],
    [402,pack(option({asset:recipient})),"REJECT"],
    [402,pack({...quote,resource:{url:"https://other.invalid/"}}),"REJECT"],
    [402,pack(option({maxTimeoutSeconds:61})),"REJECT"],
  ];
  for(const [status,header,expected] of cases) if(inspect(status,header)!==expected)throw Error("Synthetic assertion failed");
  return cases.length;
}
console.log(`Passed ${fixtureX402()} local fixture assertions`);

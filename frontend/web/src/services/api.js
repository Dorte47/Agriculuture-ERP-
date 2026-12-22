const API = '/api/v1';
export function setCredentials(username, password) { sessionStorage.setItem('agriCredentials', btoa(`${username}:${password}`)); }
export function clearCredentials() { sessionStorage.removeItem('agriCredentials'); }
export function hasCredentials() { return Boolean(sessionStorage.getItem('agriCredentials')); }
export async function api(path, options = {}) {
 const token=sessionStorage.getItem('agriCredentials');
 const response=await fetch(`${API}${path}`,{...options,headers:{'Content-Type':'application/json',...(token?{Authorization:`Basic ${token}`}:{}) ,...options.headers}});
 if(response.status===204)return null;
 const data=await response.json().catch(()=>({}));
 if(!response.ok)throw new Error(data.detail||Object.values(data).flat().join(' ')||`Request failed (${response.status})`);
 return data;
}

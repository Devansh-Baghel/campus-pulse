export class ApiError extends Error {
  constructor(public status:number, message:string) { super(message); }
}
export async function api<T>(path:string, body?:unknown, method?:string):Promise<T> {
  const response = await fetch(`/api/v1${path}`, {method:method || (body === undefined ? 'GET' : 'POST'), cache:'no-store', headers:{'Content-Type':'application/json'}, body:body === undefined ? undefined : JSON.stringify(body)});
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const message = typeof data?.detail === 'string' ? data.detail : Array.isArray(data?.detail) ? data.detail.map((d:{msg:string})=>d.msg).join('; ') : `API request failed (${response.status})`;
    throw new ApiError(response.status, message);
  }
  return data;
}

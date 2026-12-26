/** Uploads a file or image to Frappe and returns its URL. */
export async function uploadFile(file: Blob, name: string): Promise<string> {
  const form = new FormData()
  form.append('file', file, name)
  form.append('is_private', '1')
  const res = await fetch('/api/method/upload_file', {
    method: 'POST',
    headers: { 'X-Frappe-CSRF-Token': (window as any).csrf_token || '' },
    body: form,
  })
  if (!res.ok) throw new Error('The file could not be uploaded.')
  return (await res.json()).message.file_url
}

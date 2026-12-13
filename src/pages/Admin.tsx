import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { ApiError, siteApi, type ContactsContent, type News, type Photo, type SiteLink } from '../lib/site-api'
import './Admin.css'

const tabs = [
  { id: 'news', label: 'Новости', add: 'Добавить новость' },
  { id: 'photos', label: 'Фотографии', add: 'Добавить фотографию' },
  { id: 'links', label: 'Ссылки', add: 'Добавить ссылку' },
  { id: 'contact-intro', label: 'Текст страницы «Контакты»', add: '' },
] as const

type Tab = (typeof tabs)[number]['id']
type Item = News | Photo | SiteLink
type Edit = { item?: Item }

function errorMessage(error: unknown) {
  return error instanceof ApiError ? error.message : 'Не удалось связаться с сервером. Проверьте подключение и повторите попытку.'
}

export default function Admin() {
  const [session, setSession] = useState<'loading' | 'guest' | 'admin'>('loading')
  const [tab, setTab] = useState<Tab>('news')
  const [items, setItems] = useState<Item[]>([])
  const [intro, setIntro] = useState('')
  const [edit, setEdit] = useState<Edit | null>(null)
  const [removing, setRemoving] = useState<Item | null>(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loadError, setLoadError] = useState('')
  const [reload, setReload] = useState(0)
  const editor = useRef<HTMLFormElement>(null)
  const deletePrompt = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    const controller = new AbortController()
    siteApi('/admin/me', { signal: controller.signal }).then(() => setSession('admin')).catch(error => {
      if (controller.signal.aborted) return
      setSession('guest')
      if (!(error instanceof ApiError && error.status === 401)) setError(errorMessage(error))
    })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (session !== 'admin') return
    const controller = new AbortController()
    const options = { signal: controller.signal }
    async function load() {
      try {
        if (tab === 'news') setItems(await siteApi<News[]>('/admin/news', options))
        else if (tab === 'photos') {
          const gallery = await siteApi<Photo[]>('/public/gallery', options)
          setItems(gallery.filter(item => item.type === 'photo'))
        } else {
          const contacts = await siteApi<ContactsContent>('/public/contacts', options)
          setItems(contacts.links)
          setIntro(contacts.text)
        }
      } catch (error) {
        if (controller.signal.aborted) return
        if (error instanceof ApiError && error.status === 401) {
          setSession('guest')
          setError(errorMessage(error))
        } else setLoadError(errorMessage(error))
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }
    void load()
    return () => controller.abort()
  }, [session, tab, reload])

  useEffect(() => {
    if (edit) editor.current?.querySelector('input')?.focus()
  }, [edit])

  useEffect(() => {
    if (removing) deletePrompt.current?.focus()
  }, [removing])

  function refresh() {
    setLoading(true)
    setLoadError('')
    setReload(value => value + 1)
  }

  function selectTab(next: Tab) {
    if (next === tab) return
    setTab(next)
    setEdit(null)
    setRemoving(null)
    setMessage('')
    setError('')
    setLoading(true)
    setLoadError('')
  }

  async function perform(action: () => Promise<void>) {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await action()
    } catch (error) {
      if (session === 'admin' && error instanceof ApiError && error.status === 401) {
        setSession('guest')
        setEdit(null)
        setRemoving(null)
      }
      setError(errorMessage(error))
    } finally {
      setBusy(false)
    }
  }

  function login(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    void perform(async () => {
      await siteApi('/admin/login', { method: 'POST', body: JSON.stringify({ password: form.get('password') }) })
      setLoading(true)
      setLoadError('')
      setSession('admin')
    })
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const item = edit?.item
    void perform(async () => {
      const body = Object.fromEntries(fields.entries()) as Record<string, string | boolean | File>
      if (tab === 'news') body.is_published = fields.has('is_published')
      if (tab === 'photos') {
        const file = fields.get('file')
        delete body.file
        if (file instanceof File && file.size > 0) {
          const upload = new FormData()
          upload.set('file', file)
          body.image = (await siteApi<{ url: string }>('/admin/upload', { method: 'POST', body: upload })).url
        } else if (item && 'image' in item) body.image = item.image
        else throw new ApiError(422, 'Выберите файл фотографии.')
      }
      const resource = '/admin/' + tab + (item ? '/' + item.id : '')
      await siteApi(resource, {
        method: item || tab === 'contact-intro' ? 'PUT' : 'POST',
        body: JSON.stringify(body),
      })
      setEdit(null)
      setMessage('Изменения сохранены.')
      refresh()
    })
  }

  function remove() {
    if (!removing) return
    void perform(async () => {
      await siteApi('/admin/' + tab + '/' + removing.id, { method: 'DELETE' })
      setRemoving(null)
      setMessage('Запись удалена.')
      refresh()
    })
  }

  const item = edit?.item
  const news = item && 'summary' in item ? item : undefined
  const photo = item && 'image' in item ? item : undefined
  const link = item && 'url' in item ? item : undefined

  return (
    <main className="admin-page">
      <header className="admin-header">
        <div><Link to="/">← На сайт</Link><h1>Панель администратора</h1></div>
        {session === 'admin' && <button className="admin-secondary" disabled={busy} onClick={() => void perform(async () => {
          await siteApi('/admin/logout', { method: 'POST' })
          setEdit(null)
          setRemoving(null)
          setSession('guest')
        })}>Выйти</button>}
      </header>
      {session === 'loading' && <p role="status">Проверяем вход…</p>}
      {error && <p className="admin-error" role="alert">{error}</p>}
      {message && <p className="admin-success" role="status">{message}</p>}
      {session === 'guest' && (
        <form className="admin-form admin-login" onSubmit={login}>
          <label>Пароль администратора<input name="password" type="password" autoComplete="current-password" maxLength={1024} required /></label>
          <button disabled={busy}>{busy ? 'Входим…' : 'Войти'}</button>
        </form>
      )}
      {session === 'admin' && <>
        <nav className="admin-tabs" aria-label="Разделы панели">
          {tabs.map(section => <button key={section.id} disabled={busy} aria-current={tab === section.id ? 'page' : undefined} onClick={() => selectTab(section.id)}>{section.label}</button>)}
        </nav>
        {loading ? <p role="status">Загружаем данные…</p> : loadError ? (
          <div><p className="admin-error" role="alert">{loadError}</p><button onClick={refresh}>Повторить загрузку</button></div>
        ) : tab === 'contact-intro' ? (
          <form className="admin-form" onSubmit={save}>
            <div className="admin-field"><label htmlFor="contact-intro-text">Вступительный текст</label><textarea id="contact-intro-text" name="text" defaultValue={intro} rows={4} maxLength={500} required /></div>
            <button disabled={busy}>{busy ? 'Сохраняем…' : 'Сохранить'}</button>
          </form>
        ) : <>
          {edit ? (
            <form className="admin-form" ref={editor} key={item?.id ?? 'new'} onSubmit={save}>
              <h2>{item ? 'Редактирование записи' : tabs.find(section => section.id === tab)?.add}</h2>
              <fieldset disabled={busy}>
                <label>Название<input name="title" defaultValue={item?.title} maxLength={180} required /></label>
                {tab === 'news' && <>
                  <label>Рубрика<input name="category" defaultValue={news?.category} maxLength={180} required /></label>
                  <label>Краткое описание<textarea name="summary" defaultValue={news?.summary} rows={3} maxLength={500} required /></label>
                  <label>Полный текст новости<textarea name="content" defaultValue={news?.content ?? ''} rows={6} maxLength={12000} required /></label>
                  <label className="admin-checkbox"><input type="checkbox" name="is_published" defaultChecked={news?.is_published ?? true} /> Опубликовать на сайте</label>
                </>}
                {tab === 'photos' && <>
                  {photo && <img className="admin-preview" src={photo.image} alt={photo.alt} />}
                  <label>{photo ? 'Заменить фотографию (необязательно)' : 'Файл фотографии'}<input name="file" type="file" accept="image/jpeg,image/png,image/webp" required={!photo} /><small>JPG, PNG или WebP, до 8 МБ.</small></label>
                  <label>Дата или месяц<input name="date" defaultValue={photo?.date} placeholder="Декабрь 2026" maxLength={180} required /></label>
                  <label>Что изображено на фото<input name="alt" defaultValue={photo?.alt} maxLength={180} required /></label>
                  <label>Описание<textarea name="description" defaultValue={photo?.description} rows={4} maxLength={12000} required /></label>
                </>}
                {tab === 'links' && <label>Адрес ссылки<input name="url" type="url" placeholder="https://example.org" defaultValue={link?.url} required /></label>}
              </fieldset>
              <div className="admin-actions">
                <button disabled={busy}>{busy ? 'Сохраняем…' : 'Сохранить'}</button>
                <button type="button" className="admin-secondary" disabled={busy} onClick={() => { setEdit(null); setError('') }}>Отмена</button>
              </div>
            </form>
          ) : !removing && <button onClick={() => { setEdit({}); setMessage(''); setError('') }}>{tabs.find(section => section.id === tab)?.add}</button>}
          {removing && <section className="admin-form" aria-labelledby="admin-delete-title">
            <h2 id="admin-delete-title">Удалить запись «{removing.title}»?</h2>
            <div className="admin-actions">
              <button ref={deletePrompt} className="admin-secondary" disabled={busy} onClick={() => { setRemoving(null); setError('') }}>Отмена</button>
              <button className="admin-danger" disabled={busy} onClick={remove}>Подтвердить удаление</button>
            </div>
          </section>}
          {items.length === 0 ? <p>В этом разделе пока нет записей.</p> : <ul className="admin-list">
            {items.map(entry => <li key={entry.id}>
              <div className="admin-item">
                {'image' in entry && <img src={entry.image} alt="" />}
                <div><strong>{entry.title}</strong>
                  {'is_published' in entry && <small>{entry.is_published ? 'Опубликовано' : 'Черновик'}</small>}
                  {'url' in entry && <small>{entry.url}</small>}
                </div>
              </div>
              <div className="admin-actions">
                <button className="admin-secondary" disabled={busy || !!removing || !!edit} onClick={() => { setEdit({ item: entry }); setMessage(''); setError('') }}>Редактировать</button>
                <button className="admin-danger" disabled={busy || !!removing || !!edit} onClick={() => { setRemoving(entry); setMessage(''); setError('') }}>Удалить</button>
              </div>
            </li>)}
          </ul>}
        </>}
      </>}
    </main>
  )
}

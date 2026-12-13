import { Outlet, Route, Routes } from 'react-router'
import Layout from './components/Layout'
import Admin from './pages/Admin'
import Home from './pages/Home'
import Gallery from './pages/Gallery'
import { About, Contacts, Help, NotFound, Programs, Reports, Team } from './pages/StaticPages'

export default function App() {
  return (
    <Routes>
      <Route path="/admin" element={<Admin />} />
      <Route element={<Layout><Outlet /></Layout>}>
        <Route index element={<Home />} />
        <Route path="about" element={<About />} />
        <Route path="programs" element={<Programs />} />
        <Route path="team" element={<Team />} />
        <Route path="gallery" element={<Gallery />} />
        <Route path="reports" element={<Reports />} />
        <Route path="help" element={<Help />} />
        <Route path="contacts" element={<Contacts />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}

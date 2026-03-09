import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Navbar from './components/Navbar';
import Dashboard from './pages/Dashboard';
import Login from './pages/Login';
import Register from './pages/Register';
import CreateTask from './pages/CreateTask';
import { useState, useEffect } from 'react';

function App() {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const storedUser = localStorage.getItem('user');
        if (storedUser) {
            setUser(JSON.parse(storedUser));
        }
        setLoading(false);
    }, []);

    if (loading) return null;

    return (
        <Router>
            <div className="min-h-screen bg-gray-50">
                {user && <Navbar user={user} onLogout={() => setUser(null)} />}
                <main className={user ? "max-w-7xl mx-auto py-6 sm:px-6 lg:px-8" : ""}>
                    <Routes>
                        <Route path="/login" element={!user ? <Login onLogin={setUser} /> : <Navigate to="/" />} />
                        <Route path="/register" element={!user ? <Register /> : <Navigate to="/" />} />

                        <Route path="/" element={user ? <Dashboard /> : <Navigate to="/login" />} />
                        <Route path="/create-task" element={user ? <CreateTask /> : <Navigate to="/login" />} />
                    </Routes>
                </main>
            </div>
        </Router>
    );
}

export default App;

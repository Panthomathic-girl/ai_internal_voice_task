import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LayoutDashboard, PlusCircle, LogOut, User as UserIcon } from 'lucide-react';

const Navbar = ({ user, onLogout }) => {
    const location = useLocation();
    const navigate = useNavigate();

    const handleLogout = () => {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        onLogout();
        navigate('/login');
    };

    const isActive = (path) => location.pathname === path;

    return (
        <nav className="bg-white border-b border-gray-200 sticky top-0 z-50">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <div className="flex justify-between h-16">
                    <div className="flex items-center gap-8">
                        <Link to="/" className="text-xl font-bold text-gray-900 tracking-tight">
                            Saran Tracker
                        </Link>

                        <div className="hidden sm:flex sm:space-x-4">
                            <Link
                                to="/"
                                className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-all ${isActive('/')
                                    ? 'bg-primary-600 text-white shadow-lg shadow-primary-200'
                                    : 'text-gray-500 hover:text-gray-900 hover:bg-gray-100'
                                    }`}
                            >
                                <LayoutDashboard size={18} />
                                Dashboard
                            </Link>

                            {(user?.role === 'leadership' || user?.role === 'admin' || user?.role === 'project_manager') && (
                                <Link
                                    to="/create-task"
                                    className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-all ${isActive('/create-task')
                                        ? 'bg-primary-600 text-white shadow-lg shadow-primary-200'
                                        : 'text-gray-500 hover:text-gray-900 hover:bg-gray-100'
                                        }`}
                                >
                                    <PlusCircle size={18} />
                                    Create Task
                                </Link>
                            )}
                        </div>
                    </div>

                    <div className="flex items-center gap-4">
                        <div className="flex flex-col items-end mr-2">
                            <span className="text-sm font-semibold text-gray-900">{user.full_name}</span>
                            <span className="text-xs text-gray-500 capitalize">{user.role}</span>
                        </div>

                        <div className="h-10 w-10 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-bold border-2 border-primary-200">
                            {user.full_name.charAt(0)}
                        </div>

                        <button
                            onClick={handleLogout}
                            className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all"
                            title="Logout"
                        >
                            <LogOut size={20} />
                        </button>
                    </div>
                </div>
            </div>
        </nav>
    );
};

export default Navbar;

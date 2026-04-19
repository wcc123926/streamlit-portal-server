import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from typing import Dict, List
import os
from datetime import datetime

# Import our custom modules
from database import StreamlitPortalDB
from utils import (
    check_port, check_multiple_ports, check_app_ports_cached, save_uploaded_image, render_app_card,
    get_custom_css, display_user_info, display_stats, filter_apps_by_category,
    get_unique_categories, search_apps, scan_unregistered_ports_cached, display_unregistered_ports,
    get_server_ip
)

# Page configuration
st.set_page_config(
    page_title="Streamlit Portal",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database
@st.cache_resource
def init_database():
    return StreamlitPortalDB()

db = init_database()

# Apply custom CSS
st.html(get_custom_css())

def login_page():
    """Display login page"""
    st.html("""
    <div class="login-container">
        <div class="login-header">
            <h2>🚀 Streamlit Portal</h2>
            <p>Please log in to access your applications</p>
        </div>
    </div>
    """)

    cols = st.columns(3)

    with cols[1]:
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your username")
            password = st.text_input("Password", type="password", placeholder="Enter your password")
            submit_button = st.form_submit_button("🔐 Login", use_container_width=True)
            
        if submit_button:
            # Check credentials
            if username and password:
                user_info = db.authenticate_user(username, password)
                if user_info:
                    # Create portal session
                    portal_session_token = db.create_portal_session(user_info['id'])
                    
                    # Set session state
                    st.session_state.user = {
                        'id': user_info['id'],
                        'username': user_info['username'],
                        'full_name': user_info['full_name'],
                        'email': user_info['email'],
                        'role': user_info['role']
                    }
                    st.session_state.portal_session_token = portal_session_token
                    
                    # Set session cookie (used for session restoration in portal only)
                    server_ip = get_server_ip()
                    components.html(f"""
                    <script>
                        // Set portal session cookie using server IP domain
                        var serverIP = "{server_ip}";
                        
                        // Set cookie with server IP domain to match app links
                        document.cookie = "portal_session={portal_session_token}; domain=" + serverIP + "; path=/; max-age=86400; SameSite=Lax";
                        
                        // Also set without domain as fallback
                        document.cookie = "portal_session={portal_session_token}; path=/; max-age=86400; SameSite=Lax";
                    </script>
                    """, height=0)
                    
                    container = st.empty()
                    # Wait for cookie to be available
                    while not st.context.cookies.get("portal_session"):
                        container.status("🔄 Setting up session...")
                        st.rerun()
                    container.status("✅ Login successful! Redirecting...")
                    st.rerun()
                else:
                    st.error("Invalid username or password")
            else:
                st.error("Please enter both username and password")
    
    # Show default credentials
    st.markdown("""
    ---
    **Default Admin Credentials:**
    - Username: `admin`
    - Password: `admin123`
    """)

def admin_panel():
    """Admin panel for managing apps and users"""
    st.html('''
    <div class="admin-section">
        <h1>🔧 Admin Panel</h1>
    </div>
    ''')
    
    tab1, tab2, tab3 = st.tabs(["📱 Manage Apps", "👥 Manage Users", "🔐 Groups & Permissions"])
    
    with tab1:
        manage_apps_tab()
    
    with tab2:
        manage_users_tab()
    
    with tab3:
        manage_permissions_tab()
    
def manage_apps_tab():
    """Tab for managing applications"""
    st.subheader("Add/Edit Application")
    
    # Get existing apps for editing
    existing_apps = db.get_all_apps()
    app_options = ["Create New App"] + [f"{app['name']} (Port {app['port']})" for app in existing_apps]
    
    selected_app = st.selectbox("Select Application", app_options)
    
    # Initialize form values
    if selected_app == "Create New App":
        port = 8501
        name = ""
        description = ""
        category = "General"
        image_path = ""
        app_id = None
    else:
        # Parse selected app
        app_info = next((app for app in existing_apps if f"{app['name']} (Port {app['port']})" == selected_app), None)
        if app_info:
            port = app_info['port']
            name = app_info['name']
            description = app_info['description'] or ""
            category = app_info['category'] or "General"
            image_path = app_info['image_path'] or ""
            app_id = app_info['id']
    
    with st.form("app_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            port = st.number_input("Port", min_value=1, max_value=65535, value=port)
            name = st.text_input("App Name", value=name)
            category = st.selectbox("Category", 
                                  ["General", "Analytics", "ML/AI", "Dashboard", "Tools", "Games", "Other"], 
                                  index=["General", "Analytics", "ML/AI", "Dashboard", "Tools", "Games", "Other"].index(category) if category in ["General", "Analytics", "ML/AI", "Dashboard", "Tools", "Games", "Other"] else 0)
        
        with col2:
            description = st.text_area("Description", value=description, height=100)
            uploaded_file = st.file_uploader("App Image", type=['png', 'jpg', 'jpeg'], help="Upload an image for this app")
        
        submitted = st.form_submit_button("💾 Save Application")
        
        if submitted:
            if name and port:
                # Handle image upload
                if uploaded_file:
                    image_path = save_uploaded_image(uploaded_file)
                
                success = db.create_app(
                    port=port,
                    name=name,
                    description=description,
                    image_path=image_path,
                    category=category,
                    created_by=st.session_state.user['id']
                )
                
                if success:
                    st.success(f"Application '{name}' saved successfully!")
                    st.rerun()
                else:
                    st.error("Error saving application. Port might already be in use.")
            else:
                st.error("Please fill in all required fields")
    
    # Display existing apps
    if existing_apps:
        st.subheader("Existing Applications")
        st.info("💡 **App ID** is required for the `app_security.py` library. Copy the ID and use it in your app's security setup.")
        
        for app in existing_apps:
            col1, col2, col3, col4, col5 = st.columns([2, 1, 1, 1, 1])
            
            with col1:
                st.write(f"**{app['name']}** (Port {app['port']})")
                if app['description']:
                    st.caption(app['description'][:100] + "..." if len(app['description']) > 100 else app['description'])
            
            with col2:
                st.write(f"**App ID: {app['id']}**")
                st.caption("For app_security.py")
            
            with col3:
                status = "🟢 Running" if check_port(app['port']) else "🔴 Offline"
                st.write(status)
            
            with col4:
                st.write(f"Category: {app['category']}")
            
            with col5:
                if st.button(f"🗑️ Delete", key=f"delete_{app['id']}"):
                    if db.delete_app(app['id']):
                        st.success("App deleted successfully!")
                        st.rerun()
    
    # Scan for unregistered apps section
    st.divider()
    st.subheader("🔍 Scan for Unregistered Apps")
    st.write("Check for applications running on unregistered ports (8502-8600)")
    
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        if st.button("🔍 Scan for Unregistered Apps", key="scan_ports"):
            # Clear cache to force fresh scan
            scan_unregistered_ports_cached.clear()
            st.session_state.scanning_complete = True
            st.rerun()
    
    with col2:
        if st.button("🔄 Clear Cache", key="clear_scan_cache"):
            scan_unregistered_ports_cached.clear()
            if 'scanning_complete' in st.session_state:
                del st.session_state.scanning_complete
            st.success("Cache cleared!")
    
    # Display scan results if scan was completed
    if st.session_state.get('scanning_complete', False):
        # Get registered ports
        registered_ports = [app['port'] for app in existing_apps]
        
        # Scan for unregistered ports
        with st.spinner("Scanning ports 8502-8600 for unregistered apps..."):
            unregistered_ports = scan_unregistered_ports_cached(8502, 8600, registered_ports)
        
        # Display results
        display_unregistered_ports(unregistered_ports)
        
        # Add note about cache
        st.info("💡 **Tip:** Results are cached for 1 minute. Use 'Clear Cache' to force a fresh scan.")

def manage_users_tab():
    """Tab for managing users"""
    st.subheader("👤 User Management")
    
    existing_users = db.get_all_users()
    user_options = ["Create New User"] + [f"{user['username']} ({user['full_name'] or 'No Name'})" for user in existing_users]
    
    default_index = 0
    if 'selected_user_edit' in st.session_state:
        saved_selection = st.session_state.selected_user_edit
        if saved_selection in user_options:
            default_index = user_options.index(saved_selection)
            del st.session_state.selected_user_edit
    
    selected_user = st.selectbox("Select User", user_options, index=default_index)
    
    is_editing = selected_user != "Create New User"
    user_id = None
    username = ""
    full_name = ""
    email = ""
    password = ""
    role = "user"
    groups = ""
    
    if is_editing:
        user_info = next((u for u in existing_users 
                         if f"{u['username']} ({u['full_name'] or 'No Name'})" == selected_user), None)
        if user_info:
            username = user_info['username']
            full_name = user_info['full_name'] or ""
            email = user_info['email'] or ""
            role = user_info['role']
            user_groups = db.get_user_groups(user_info['id'])
            groups = ', '.join(user_groups)
            user_id = user_info['id']
    
    with st.form("user_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            username = st.text_input("Username", value=username, disabled=is_editing)
            full_name = st.text_input("Full Name", value=full_name)
            email = st.text_input("Email", value=email)
        
        with col2:
            if is_editing:
                password = st.text_input("New Password (leave empty to keep)", type="password", value="")
            else:
                password = st.text_input("Password", type="password", value=password)
            role = st.selectbox("Role", ["user", "admin"], index=0 if role == "user" else 1)
            groups = st.text_input("Groups (comma-separated)", value=groups)
        
        submit_text = "Update User" if is_editing else "Create User"
        submitted = st.form_submit_button(submit_text, use_container_width=True)
        
        if submitted:
            if is_editing:
                update_success = True
                if password:
                    update_success = db.update_user(user_id, username=None, password=password, 
                                                   full_name=full_name, email=email, role=role)
                else:
                    update_success = db.update_user(user_id, username=None, password=None, 
                                                   full_name=full_name, email=email, role=role)
                
                if update_success and groups is not None:
                    group_list = [g.strip() for g in groups.split(',') if g.strip()]
                    db.set_user_groups(user_id, group_list)
                
                if update_success:
                    if password:
                        st.success(f"✅ Updated: {username} (password changed)")
                    else:
                        st.success(f"✅ Updated: {username}")
                    st.rerun()
                else:
                    st.error(f"❌ Failed to update: {username}")
            else:
                if username and password:
                    if len(password) < 6:
                        st.error("❌ Password must be at least 6 characters")
                    else:
                        success = db.create_user(username, password, full_name, email, role)
                        if success:
                            user = db.get_user_by_username(username)
                            if user and groups:
                                group_list = [g.strip() for g in groups.split(',') if g.strip()]
                                for g in group_list:
                                    db.add_user_to_group(user['id'], g)
                            st.success(f"✅ Created: {username}")
                            st.rerun()
                        else:
                            st.error(f"❌ Username '{username}' already exists")
                else:
                    if not username:
                        st.error("❌ Enter a username")
                    if not password:
                        st.error("❌ Enter a password")
    
    st.divider()
    
    non_admin_users = [u for u in existing_users if u['username'] != 'admin']
    
    if len(existing_users) == 1 and not non_admin_users:
        st.subheader("👥 Existing Users")
        st.html("""
        <div class="no-apps">
            <div class="no-apps-icon">👤</div>
            <h3>No users yet</h3>
            <p>Only the default admin account exists. Create your first user above.</p>
        </div>
        """)
    else:
        st.subheader("👥 Existing Users")
        
        for user in existing_users:
            with st.container():
                col1, col2, col3, col4, col5 = st.columns([3, 2, 2, 1, 1])
                
                with col1:
                    st.write(f"**{user['username']}**")
                    if user['full_name']:
                        st.caption(f"{user['full_name']}")
                    if user['email']:
                        st.caption(f"📧 {user['email']}")
                
                with col2:
                    role_badge = "Admin" if user['role'] == 'admin' else "User"
                    st.write(f"**{role_badge}**")
                    user_groups = db.get_user_groups(user['id'])
                    if user_groups:
                        st.caption(f"Groups: {', '.join(user_groups)}")
                    else:
                        st.caption("No groups")
                    
                    accessible_apps = db.get_accessible_apps(user['id'])
                    app_count = len(accessible_apps)
                    
                    if user['role'] == 'admin':
                        st.caption(f"📱 Access: {app_count} app{'s' if app_count != 1 else ''}")
                        st.caption("   (Admin: sees all apps, not affected by permissions)")
                    else:
                        if app_count > 0:
                            app_names = [app['name'] for app in accessible_apps[:3]]
                            if len(accessible_apps) > 3:
                                app_names.append(f"...+{len(accessible_apps)-3}")
                            st.caption(f"📱 Access: {app_count} app{'s' if app_count != 1 else ''}")
                            st.caption(f"   → {', '.join(app_names)}")
                        else:
                            st.error("🚫 No app access")
                            st.caption("   This user cannot access any apps")
                
                with col3:
                    status = "Active" if user['is_active'] else "Inactive"
                    st.write(status)
                    if user['last_login']:
                        last_login = pd.to_datetime(user['last_login']).strftime('%Y-%m-%d %H:%M')
                        st.caption(f"Last: {last_login}")
                    else:
                        st.caption("Never logged in")
                
                with col4:
                    if st.button("Edit", key=f"edit_user_{user['id']}", use_container_width=True):
                        st.session_state.selected_user_edit = f"{user['username']} ({user['full_name'] or 'No Name'})"
                        st.rerun()
                
                with col5:
                    can_delete = (user['username'] != 'admin' and 
                                user['id'] != st.session_state.user['id'])
                    
                    if can_delete:
                        if st.button("🗑️", key=f"delete_user_{user['id']}", use_container_width=True):
                            st.session_state.delete_confirm_user_id = user['id']
                            st.session_state.delete_confirm_username = user['username']
                            st.rerun()
                    else:
                        st.button("🔒", key=f"protected_user_{user['id']}", 
                                disabled=True, use_container_width=True)
                
                st.divider()
    
    if 'delete_confirm_user_id' in st.session_state:
        user_id = st.session_state.delete_confirm_user_id
        username = st.session_state.delete_confirm_username
        
        st.error(f"⚠️ Delete user: {username}")
        
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("✅ Confirm Delete", key="confirm_delete_yes", use_container_width=True):
                if db.delete_user(user_id):
                    st.success(f"✅ Deleted: {username}")
                    del st.session_state.delete_confirm_user_id
                    del st.session_state.delete_confirm_username
                    st.rerun()
                else:
                    st.error(f"❌ Failed to delete: {username}")
        with col2:
            if st.button("❌ Cancel", key="confirm_delete_no", use_container_width=True):
                del st.session_state.delete_confirm_user_id
                del st.session_state.delete_confirm_username
                st.rerun()

def manage_permissions_tab():
    """Tab for managing group permissions"""
    st.subheader("🔐 App Permissions")
    
    apps = db.get_all_apps()
    all_groups = db.get_all_groups()
    
    if not apps:
        st.html("""
        <div class="no-apps">
            <div class="no-apps-icon">📱</div>
            <h3>No apps yet</h3>
            <p>Add apps first to configure permissions.</p>
        </div>
        """)
        st.info("👉 Go to '📱 Manage Apps' tab to add an app.")
        return
    
    if not all_groups:
        st.warning("⚠️ No user groups found")
        st.info("💡 Groups are created when you edit users. Go to '👥 Manage Users' and add groups to users.")
        st.divider()
    
    if 'permission_save_success' in st.session_state:
        save_info = st.session_state.permission_save_success
        app_name = save_info['app_name']
        access_type = save_info['access_type']
        details = save_info['details']
        
        st.success(f"✅ Saved: {app_name} permissions updated")
        
        if access_type == 'public':
            st.info("🌐 This app is now PUBLIC - all users can access it")
        elif access_type == 'restricted':
            st.info(f"🔒 This app is now RESTRICTED - {details}")
        else:
            st.warning("🚫 This app is now LOCKED - no users can access it")
        
        st.info("👉 Switch to '👥 Manage Users' tab to verify user access counts")
        
        del st.session_state.permission_save_success
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        selected_app = st.selectbox("Select App", [f"{app['name']} (Port {app['port']})" for app in apps])
    
    with col2:
        st.metric("Groups", len(all_groups))
    
    if selected_app:
        app_info = next((app for app in apps if f"{app['name']} (Port {app['port']})" == selected_app), None)
        
        if app_info:
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT group_name FROM app_permissions WHERE app_id = ?', (app_info['id'],))
            current_groups = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            current_regular_groups = [g for g in current_groups if g != "__public__"]
            all_groups_combined = list(set(all_groups + current_regular_groups))
            all_groups_combined.sort()
            
            group_display_map = {}
            group_display_map["🌐 Public"] = "🌐 Public"
            for g in all_groups_combined:
                user_count = db.get_group_user_count(g)
                if user_count > 0:
                    group_display_map[g] = f"{g} ({user_count})"
                else:
                    group_display_map[g] = f"{g} (0 users - no members)"
            
            available_groups_with_count = ["🌐 Public"] + [group_display_map[g] for g in all_groups_combined]
            
            display_current_groups = []
            has_public = "__public__" in current_groups
            
            if has_public:
                display_current_groups.append("🌐 Public")
            for g in current_regular_groups:
                if g in group_display_map:
                    display_current_groups.append(group_display_map[g])
            
            selected_groups_with_count = st.multiselect(
                "Who can access this app?",
                options=available_groups_with_count,
                default=display_current_groups
            )
            
            selected_groups = []
            for g in selected_groups_with_count:
                if g == "🌐 Public":
                    selected_groups.append(g)
                else:
                    for original_g in all_groups_combined:
                        if g == group_display_map.get(original_g, ""):
                            selected_groups.append(original_g)
                            break
            
            if "🌐 Public" in selected_groups:
                st.success("🌐 Public: All users can access")
                if len(selected_groups) > 1:
                    st.info("💡 Public takes priority - other groups are redundant")
            elif selected_groups:
                st.info(f"🔒 Restricted: {', '.join(selected_groups)}")
            else:
                st.error("🚫 Locked: No users can access")
                st.info("💡 Select 'Public' or groups to grant access")
            
            original_set = set(display_current_groups)
            new_set = set(selected_groups_with_count)
            added = new_set - original_set
            removed = original_set - new_set
            
            if added or removed:
                changes_col1, changes_col2 = st.columns(2)
                with changes_col1:
                    if added:
                        st.success(f"+ Add: {', '.join(added)}")
                with changes_col2:
                    if removed:
                        st.warning(f"- Remove: {', '.join(removed)}")
            
            if st.button("💾 Save", type="primary", use_container_width=True):
                db_groups = []
                if "🌐 Public" in selected_groups:
                    db_groups.append("__public__")
                regular_groups = [g for g in selected_groups if g != "🌐 Public"]
                db_groups.extend(regular_groups)
                
                success = db.set_app_permissions(app_info['id'], db_groups)
                
                if success:
                    if "__public__" in db_groups:
                        st.session_state.permission_save_success = {
                            'app_name': app_info['name'],
                            'access_type': 'public',
                            'details': '',
                            'group_count': 0,
                            'total_users': 'All'
                        }
                    elif db_groups:
                        group_count = len(db_groups)
                        total_users = 0
                        group_details_list = []
                        for g in db_groups:
                            user_count = db.get_group_user_count(g)
                            total_users += user_count
                            if user_count > 0:
                                group_details_list.append(f"{g} ({user_count})")
                            else:
                                group_details_list.append(f"{g} (0 users)")
                        st.session_state.permission_save_success = {
                            'app_name': app_info['name'],
                            'access_type': 'restricted',
                            'details': ', '.join(group_details_list),
                            'group_count': group_count,
                            'total_users': total_users
                        }
                    else:
                        st.session_state.permission_save_success = {
                            'app_name': app_info['name'],
                            'access_type': 'locked',
                            'details': '',
                            'group_count': 0,
                            'total_users': 0
                        }
                    st.rerun()
                else:
                    st.error(f"❌ Failed to save permissions for {app_info['name']}")

def main_dashboard():
    """Main dashboard for users"""
    # Header
    st.html("""
    <div class="main-header">
        <h1>🚀 Streamlit Portal</h1>
        <p>Your gateway to all Streamlit applications</p>
    </div>
    """)
    
    # Get user's accessible apps first
    accessible_apps = db.get_accessible_apps(st.session_state.user['id'])
    
    # Only check ports for apps this user can access (much faster!)
    app_ports = [app['port'] for app in accessible_apps]
    
    if app_ports:
        # Use cached port checking - only check relevant ports
        port_status = check_app_ports_cached(app_ports)
        
        # Add running status to apps
        for app in accessible_apps:
            app['is_running'] = port_status.get(app['port'], False)
        
        # Show cache info
        st.html("""
        <div class="refresh-info">
            ℹ️ Port status is cached for 30 seconds for better performance. 
            Refresh the page to check again.
        </div>
        """)
    else:
        # No apps to check
        for app in accessible_apps:
            app['is_running'] = False
    
    # Statistics
    total_users = len(db.get_all_users()) if st.session_state.user['role'] == 'admin' else None
    display_stats(len(accessible_apps), len([app for app in accessible_apps if app['is_running']]), total_users)
    
    # Refresh button for cache control
    col1, col2 = st.columns([5, 1])
    with col2:
        if st.button("🔄 Refresh Status"):
            check_app_ports_cached.clear()
            st.rerun()
    
    with col1:
        search_term = st.text_input("🔍 Search apps...", placeholder="Search by name, description, or category")
    
    with col2:
        categories = ["All"] + get_unique_categories(accessible_apps)
        selected_category = st.selectbox("Filter by Category", categories)
    
    # Filter apps
    filtered_apps = search_apps(accessible_apps, search_term)
    filtered_apps = filter_apps_by_category(filtered_apps, selected_category)
    
    # Display apps
    if filtered_apps:
        # Create grid of app cards
        cols = st.columns(3)
        server_ip = get_server_ip()
        for i, app in enumerate(filtered_apps):
            with cols[i % 3]:
                card_html = render_app_card(app, app['is_running'], db, server_ip=server_ip, user_id=st.session_state.user['id'])
                st.html(card_html)
    else:
        if search_term or selected_category != "All":
            st.html("""
            <div class="no-apps">
                <div class="no-apps-icon">🔍</div>
                <h3>No apps found</h3>
                <p>Try adjusting your search criteria</p>
            </div>
            """)
        else:
            st.html("""
            <div class="no-apps">
                <div class="no-apps-icon">📱</div>
                <h3>No apps available</h3>
                <p>Contact your administrator to get access to applications</p>
            </div>
            """)

def main():
    """Main application function"""
    
    # CRITICAL: Block localhost access entirely for cookie consistency
    # This ensures cookies work properly across portal and proxy
    try:
        # Check if accessed via localhost using st.context.url
        current_url = st.context.url
        
        # Check if user is accessing via localhost or 127.0.0.1
        if ("localhost" in current_url or "127.0.0.1" in current_url):
            
            # Get server IP
            server_ip = get_server_ip()
            
            # Only block if we can get a valid server IP and it's not localhost
            if server_ip and server_ip != "localhost" and server_ip != "127.0.0.1":
                # Block access entirely with clear message
                st.error("🚫 **Localhost Access Blocked**")
                st.warning("""
                **Why?** Apps won't work properly when accessed via localhost due to cookie domain restrictions.
                
                **Solution:** Use the IP version of the portal for full functionality.
                """)
                
                # Create the IP version URL - always use port 8501
                ip_url = f"http://{server_ip}:8501"
                
                st.info(f"**Click the link below to access the portal:**")
                
                col1, col2 = st.columns([1, 2])
                with col1:
                    st.page_link(ip_url, label="🌐 Access Portal via IP", icon="🔗")
                with col2:
                    st.code(ip_url)
                
                st.markdown("---")
                st.markdown("*This restriction ensures all apps work properly with secure authentication.*")
                
                # STOP execution here - don't show the portal
                st.stop()
    except:
        # If check fails, continue normally
        pass
    
    # Initialize session state
    if 'initialized' not in st.session_state:
        st.session_state.initialized = True
        st.session_state.last_session_check = datetime.now()
    
    # Try to restore session from cookie if not logged in
    if 'user' not in st.session_state:
        # Check for portal session cookie using Streamlit's built-in cookie access
        portal_session_token = st.context.cookies.get("portal_session")
        
        if portal_session_token:
            # Validate the portal session
            user_info = db.validate_portal_session(portal_session_token)
            if user_info:
                # Restore user session
                st.session_state.user = {
                    'id': user_info['id'],
                    'username': user_info['username'],
                    'full_name': user_info['full_name'],
                    'email': user_info['email'],
                    'role': user_info['role']
                }
                st.session_state.portal_session_token = portal_session_token
                st.rerun()
            else:
                # Clear invalid cookie by setting expired cookie
                server_ip = get_server_ip()
                components.html(f"""
                <script>
                    // Clear invalid portal session cookie
                    var serverIP = "{server_ip}";
                    
                    // Clear with server IP domain (primary)
                    document.cookie = "portal_session=; domain=" + serverIP + "; path=/; max-age=0; SameSite=Lax";
                    
                    // Clear with no explicit domain (fallback)
                    document.cookie = "portal_session=; path=/; max-age=0; SameSite=Lax";
                </script>
                """, height=0)
        else:
            # No portal session cookie found, show login form
            pass
    
    # Check if portal session is still valid periodically
    if ('user' in st.session_state and 
        hasattr(st.session_state, 'portal_session_token') and
        st.session_state.portal_session_token):
        
        # Check every 30 seconds
        if (not hasattr(st.session_state, 'last_session_check') or 
            (datetime.now() - st.session_state.last_session_check).total_seconds() > 30):
            
            # Validate current portal session
            user_info = db.validate_portal_session(st.session_state.portal_session_token)
            if not user_info:
                # Session expired, create new one
                new_portal_session_token = db.create_portal_session(st.session_state.user['id'])
                st.session_state.portal_session_token = new_portal_session_token
                
                # Update the cookie with the new session token
                server_ip = get_server_ip()
                components.html(f"""
                <script>
                    // Update portal session cookie with new token
                    var serverIP = "{server_ip}";
                    
                    // Set cookie with server IP domain to match app links
                    document.cookie = "portal_session={new_portal_session_token}; domain=" + serverIP + "; path=/; max-age=86400; SameSite=Lax";
                    
                    // Also set without domain as fallback
                    document.cookie = "portal_session={new_portal_session_token}; path=/; max-age=86400; SameSite=Lax";
                </script>
                """, height=0)
                
            else:
                # Update last check time
                st.session_state.last_session_check = datetime.now()
    
    # Check if user is logged in
    if 'user' not in st.session_state:
        login_page()
        return
    
    # Display user info in sidebar
    display_user_info(st.session_state.user)
    
    # Navigation
    if st.session_state.user['role'] == 'admin':
        page = st.sidebar.selectbox("Navigation", ["🏠 Dashboard", "🔧 Admin Panel"])
        
        if page == "🏠 Dashboard":
            main_dashboard()
        else:
            admin_panel()
    else:
        main_dashboard()

if __name__ == "__main__":
    main() 
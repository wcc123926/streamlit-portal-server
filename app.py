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
    st.subheader("👤 Add/Edit User")
    st.info("💡 **How to use**: Select an existing user from the dropdown to edit, or choose 'Create New User' to add someone new.")
    
    # Get existing users for editing
    existing_users = db.get_all_users()
    user_options = ["Create New User"] + [f"{user['username']} ({user['full_name'] or 'No Name'})" for user in existing_users]
    
    # Determine default selection from session state (if edit button was clicked)
    default_index = 0
    if 'selected_user_edit' in st.session_state:
        saved_selection = st.session_state.selected_user_edit
        if saved_selection in user_options:
            default_index = user_options.index(saved_selection)
            # Clear after use
            del st.session_state.selected_user_edit
    
    selected_user = st.selectbox("Select User", user_options, index=default_index)
    
    # Show mode indicator
    if selected_user == "Create New User":
        st.info("📝 **Mode**: Creating a new user")
    else:
        st.success(f"📝 **Mode**: Editing user - {selected_user}")
    
    # Initialize form values
    if selected_user == "Create New User":
        username = ""
        full_name = ""
        email = ""
        password = ""
        role = "user"
        groups = ""
        user_id = None
        is_editing = False
    else:
        # Parse selected user
        user_info = next((user for user in existing_users 
                         if f"{user['username']} ({user['full_name'] or 'No Name'})" == selected_user), None)
        if user_info:
            username = user_info['username']
            full_name = user_info['full_name'] or ""
            email = user_info['email'] or ""
            password = ""  # Don't show existing password
            role = user_info['role']
            user_groups = db.get_user_groups(user_info['id'])
            groups = ', '.join(user_groups)
            user_id = user_info['id']
            is_editing = True
    
    with st.form("user_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            username = st.text_input("Username", value=username, disabled=is_editing,
                                   help="Username cannot be changed after creation")
            full_name = st.text_input("Full Name", value=full_name,
                                     help="Display name for the user")
            email = st.text_input("Email", value=email,
                                help="Contact email address")
        
        with col2:
            if is_editing:
                password = st.text_input("New Password (leave empty to keep current)", type="password", value="",
                                       help="Only fill this if you want to change the password")
                st.caption("💡 Leave password empty to keep the current password")
            else:
                password = st.text_input("Password", type="password", value=password,
                                       help="Initial password for the new user")
            role = st.selectbox("Role", ["user", "admin"], index=0 if role == "user" else 1,
                               help="Admin = Full access to manage apps and users | User = Only access assigned apps")
            groups = st.text_input("Groups (comma-separated)", value=groups, 
                                 help="Groups determine which apps this user can access. e.g., developers, analysts, managers")
        
        # Submit button text changes based on mode
        submit_text = "💾 Update User" if is_editing else "👤 Create User"
        submitted = st.form_submit_button(submit_text, use_container_width=True)
        
        if submitted:
            if is_editing:
                # Update existing user
                if full_name or email or role or password or groups:
                    # Show what's being updated
                    changes = []
                    if password:
                        changes.append("🔑 Password")
                    if full_name:
                        changes.append("👤 Full Name")
                    if email:
                        changes.append("📧 Email")
                    changes.append(f"🔐 Role ({role})")
                    if groups:
                        changes.append(f"👥 Groups ({groups})")
                    
                    if password:
                        st.info(f"🔄 Updating: {', '.join(changes)}")
                    
                    # Update user basic info
                    update_success = True
                    if password:  # Only update password if provided
                        update_success = db.update_user(user_id, username=None, password=password, 
                                                       full_name=full_name, email=email, role=role)
                    else:
                        update_success = db.update_user(user_id, username=None, password=None, 
                                                       full_name=full_name, email=email, role=role)
                    
                    # Update groups
                    if update_success and groups is not None:
                        group_list = [g.strip() for g in groups.split(',') if g.strip()]
                        db.set_user_groups(user_id, group_list)
                    
                    if update_success:
                        if password:
                            st.success(f"✅ User '{username}' updated successfully! Password has been changed.")
                        else:
                            st.success(f"✅ User '{username}' updated successfully!")
                        st.rerun()
                    else:
                        st.error(f"❌ Failed to update user '{username}'. Please check the input and try again.")
                else:
                    st.warning("⚠️ No changes detected. Please modify at least one field to update.")
            else:
                # Create new user
                if username and password:
                    # Validate password strength (simple check)
                    if len(password) < 6:
                        st.error("❌ Password is too short. Please use at least 6 characters.")
                    else:
                        success = db.create_user(username, password, full_name, email, role)
                        if success:
                            # Add user to groups
                            user = db.get_user_by_username(username)
                            if user and groups:
                                group_list = [g.strip() for g in groups.split(',') if g.strip()]
                                for group in group_list:
                                    db.add_user_to_group(user['id'], group)
                            
                            st.success(f"✅ User '{username}' created successfully!")
                            st.info(f"📋 User details: Role={role}, Groups={groups or 'None'}")
                            st.rerun()
                        else:
                            st.error(f"❌ Failed to create user '{username}'. Username might already exist.")
                            st.warning("💡 Try using a different username.")
                else:
                    if not username:
                        st.error("❌ Please enter a username.")
                    if not password:
                        st.error("❌ Please enter a password.")
    
    # Display existing users with edit/delete options
    st.divider()
    
    # Count non-admin users for better context
    non_admin_users = [u for u in existing_users if u['username'] != 'admin']
    
    if len(existing_users) == 1 and not non_admin_users:
        st.subheader("👥 Existing Users")
        st.html("""
        <div class="no-apps">
            <div class="no-apps-icon">👤</div>
            <h3>No additional users</h3>
            <p>Only the default admin account exists. Create more users above to get started.</p>
        </div>
        """)
    else:
        st.subheader("👥 Existing Users")
        st.info("💡 **Tip**: Select a user from the dropdown above to edit their details. Click the trash icon to delete a user.")
        
        for user in existing_users:
            with st.container():
                col1, col2, col3, col4, col5 = st.columns([3, 2, 2, 1, 1])
                
                with col1:
                    st.write(f"**{user['username']}**")
                    if user['full_name']:
                        st.caption(f"👤 {user['full_name']}")
                    if user['email']:
                        st.caption(f"📧 {user['email']}")
                
                with col2:
                    role_badge = "🔑 Admin" if user['role'] == 'admin' else "👤 User"
                    st.write(role_badge)
                    user_groups = db.get_user_groups(user['id'])
                    if user_groups:
                        st.caption(f"Groups: {', '.join(user_groups)}")
                    else:
                        st.caption("No groups assigned")
                
                with col3:
                    status = "🟢 Active" if user['is_active'] else "🔴 Inactive"
                    st.write(status)
                    if user['last_login']:
                        last_login = pd.to_datetime(user['last_login']).strftime('%Y-%m-%d %H:%M')
                        st.caption(f"Last login: {last_login}")
                    else:
                        st.caption("Never logged in")
                
                with col4:
                    if st.button("✏️ Edit", key=f"edit_user_{user['id']}", 
                               help=f"Edit user: {user['username']}", use_container_width=True):
                        # Store selected user in session state for the selectbox
                        st.session_state.selected_user_edit = f"{user['username']} ({user['full_name'] or 'No Name'})"
                        st.rerun()
                
                with col5:
                    # Prevent deleting the admin user or current user
                    can_delete = (user['username'] != 'admin' and 
                                user['id'] != st.session_state.user['id'])
                    
                    if can_delete:
                        if st.button("🗑️", key=f"delete_user_{user['id']}", 
                                   help=f"Delete user: {user['username']}", use_container_width=True):
                            # Store confirmation request in session state
                            st.session_state.delete_confirm_user_id = user['id']
                            st.session_state.delete_confirm_username = user['username']
                            st.rerun()
                    else:
                        st.button("🔒", key=f"protected_user_{user['id']}", 
                                disabled=True, help="Cannot delete: Admin or current user", use_container_width=True)
                
                st.divider()
    
    # Handle delete confirmation
    if 'delete_confirm_user_id' in st.session_state:
        user_id = st.session_state.delete_confirm_user_id
        username = st.session_state.delete_confirm_username
        
        st.error(f"⚠️ **Confirm Deletion**")
        st.warning(f"Are you sure you want to delete user **{username}**? This action cannot be undone.")
        
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("✅ Yes, Delete", key="confirm_delete_yes", use_container_width=True):
                if db.delete_user(user_id):
                    st.success(f"✅ User '{username}' deleted successfully!")
                    # Clear confirmation state
                    del st.session_state.delete_confirm_user_id
                    del st.session_state.delete_confirm_username
                    st.rerun()
                else:
                    st.error(f"❌ Failed to delete user '{username}'. Please try again.")
        with col2:
            if st.button("❌ Cancel", key="confirm_delete_no", use_container_width=True):
                del st.session_state.delete_confirm_user_id
                del st.session_state.delete_confirm_username
                st.rerun()

def manage_permissions_tab():
    """Tab for managing group permissions"""
    st.subheader("🔐 Groups & Permissions")
    st.info("💡 **How permissions work**: Control which user groups can access each app. 'Public' means anyone can access. 'No groups selected' means no one can access.")
    
    apps = db.get_all_apps()
    all_groups = db.get_all_groups()
    
    # Check for empty states
    if not apps:
        st.html("""
        <div class="no-apps">
            <div class="no-apps-icon">📱</div>
            <h3>No apps configured</h3>
            <p>You need to add applications first before setting permissions.</p>
        </div>
        """)
        st.info("👉 Go to '📱 Manage Apps' tab to add your first application.")
        return
    
    if not all_groups:
        st.warning("⚠️ **No user groups found**")
        st.info("""
        **Why groups matter**: Groups let you control access to apps. For example:
        - Create users in the `developers` group to give them access to dev tools
        - Create users in the `analysts` group to give them access to analytics apps
        
        **How to create groups**: When adding or editing a user, enter group names in the 'Groups' field.
        """)
        st.divider()
    
    st.subheader("📋 Configure App Permissions")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        selected_app = st.selectbox(
            "Select App to Configure", 
            [f"{app['name']} (Port {app['port']})" for app in apps],
            help="Choose which application you want to set permissions for"
        )
    
    with col2:
        st.metric("Available Groups", len(all_groups), 
                  help="Number of unique groups across all users")
    
    if selected_app:
        app_info = next((app for app in apps if f"{app['name']} (Port {app['port']})" == selected_app), None)
        
        if app_info:
            st.divider()
            
            # Get current permissions
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT group_name FROM app_permissions WHERE app_id = ?', (app_info['id'],))
            current_groups = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            # Display app info card
            col_app1, col_app2, col_app3 = st.columns([3, 2, 2])
            
            with col_app1:
                st.subheader(f"📱 {app_info['name']}")
                if app_info['description']:
                    st.caption(app_info['description'])
            
            with col_app2:
                st.metric("Port", app_info['port'])
            
            with col_app3:
                # Check if app has any permissions
                has_any_permission = len(current_groups) > 0
                has_public = "__public__" in current_groups
                
                if has_public:
                    st.metric("Access", "🌐 Public", 
                             help="All users can access this app")
                elif has_any_permission:
                    st.metric("Access", "🔒 Restricted", 
                             help=f"Only {len([g for g in current_groups if g != '__public__'])} group(s) can access")
                else:
                    st.metric("Access", "🚫 Locked", 
                             help="No users can access this app")
            
            st.divider()
            
            # Add special "Public" option to groups list
            available_groups = ["🌐 Public (All Users)"] + all_groups
            
            # Map current groups to include Public option if present
            display_current_groups = []
            has_public_access = "__public__" in current_groups
            
            if has_public_access:
                display_current_groups.append("🌐 Public (All Users)")
            
            # Add other groups (excluding the special __public__ marker)
            display_current_groups.extend([g for g in current_groups if g != "__public__"])
            
            # Permission configuration section
            st.subheader("⚙️ Permission Settings")
            
            # Multi-select for groups
            selected_groups = st.multiselect(
                "Which groups can access this app?",
                options=available_groups,
                default=display_current_groups,
                help="🌐 Public (All Users) = Anyone can access this app, regardless of group membership"
            )
            
            # Show current access level preview
            st.divider()
            st.subheader("👁️ Access Preview")
            
            if "🌐 Public (All Users)" in selected_groups:
                st.success("""
                🌐 **Public Access Enabled**
                
                ✅ **Who can access**: ALL users (including users not in any group)
                ✅ **Use case**: Apps that should be available to everyone in your organization
                """)
                
                # Show warning if public + other groups selected
                if len(selected_groups) > 1:
                    st.warning("""
                    ⚠️ **Note**: You selected 'Public' along with other groups. 
                    When 'Public' is enabled, **everyone can access** - the other group selections don't add any additional restrictions.
                    """)
            elif selected_groups:
                group_names = [g for g in selected_groups if g != "🌐 Public (All Users)"]
                if group_names:
                    st.info(f"""
                    🔒 **Group-Only Access**
                    
                    ✅ **Who can access**: Only users in these groups: {', '.join(group_names)}
                    ✅ **Number of groups**: {len(group_names)}
                    ⚠️ **Users not in these groups will NOT see this app**
                    """)
            else:
                st.error("""
                🚫 **No Access Configured**
                
                ❌ **Who can access**: NO ONE (not even admins will see this app on their dashboard)
                ⚠️ **This app is effectively hidden**
                
                **To fix this**:
                1. Select '🌐 Public (All Users)' to make it available to everyone
                2. OR select specific groups that should have access
                """)
            
            st.divider()
            
            # Calculate what changed (for feedback)
            original_set = set(display_current_groups)
            new_set = set(selected_groups)
            
            added = new_set - original_set
            removed = original_set - new_set
            
            if added or removed:
                st.subheader("📋 Pending Changes")
                
                changes_col1, changes_col2 = st.columns(2)
                
                with changes_col1:
                    if added:
                        st.success(f"✅ Will be ADDED: {', '.join(added)}")
                    else:
                        st.info("ℹ️ No groups will be added")
                
                with changes_col2:
                    if removed:
                        st.warning(f"⚠️ Will be REMOVED: {', '.join(removed)}")
                    else:
                        st.info("ℹ️ No groups will be removed")
            
            # Update button with confirmation
            update_button = st.button(
                "💾 Save Permission Changes", 
                type="primary",
                use_container_width=True,
                help="Click to apply these permission changes"
            )
            
            if update_button:
                # Convert display groups back to database groups
                db_groups = []
                
                if "🌐 Public (All Users)" in selected_groups:
                    db_groups.append("__public__")
                
                # Add regular groups (excluding Public option)
                regular_groups = [g for g in selected_groups if g != "🌐 Public (All Users)"]
                db_groups.extend(regular_groups)
                
                with st.spinner("🔄 Updating permissions..."):
                    success = db.set_app_permissions(app_info['id'], db_groups)
                
                if success:
                    st.divider()
                    st.balloons()
                    
                    if "__public__" in db_groups:
                        st.success(f"""
                        ✅ **Permissions Updated Successfully!**
                        
                        📱 App: **{app_info['name']}**
                        🌐 **New Status**: **PUBLIC** - All users can now access this app
                        """)
                    elif db_groups:
                        group_count = len(db_groups)
                        st.success(f"""
                        ✅ **Permissions Updated Successfully!**
                        
                        📱 App: **{app_info['name']}**
                        🔒 **New Status**: Restricted to {group_count} group(s)
                        👥 Groups: {', '.join(db_groups)}
                        """)
                    else:
                        st.warning(f"""
                        ⚠️ **Permissions Updated**
                        
                        📱 App: **{app_info['name']}**
                        🚫 **New Status**: **NO ACCESS** - No users can access this app
                        
                        💡 If this was unintended, select 'Public' or specific groups above.
                        """)
                    
                    # Show summary of changes
                    if added:
                        st.info(f"✅ Added access for: {', '.join(added)}")
                    if removed:
                        st.info(f"❌ Removed access for: {', '.join(removed)}")
                    
                    st.rerun()
                else:
                    st.error(f"""
                    ❌ **Failed to update permissions**
                    
                    Something went wrong while saving permissions for '{app_info['name']}'.
                    
                    **Please try:**
                    1. Refresh the page and try again
                    2. Check if the app still exists in the database
                    """)
            
            # Show helpful information about groups
            st.divider()
            st.subheader("💡 Tips & Info")
            
            with st.expander("📖 How do permissions work?", expanded=False):
                st.markdown("""
                **Permission Hierarchy:**
                
                1. **🌐 Public Access** (highest priority)
                   - If selected, ALL users can access the app
                   - Other group selections are irrelevant when Public is enabled
                
                2. **🔒 Group-Based Access**
                   - Only users who are members of at least one selected group can access the app
                   - Users must be explicitly added to groups (edit a user to set their groups)
                
                3. **🚫 No Access** (if nothing selected)
                   - The app won't appear on ANY user's dashboard
                   - Useful for temporarily disabling access to an app
                
                **Admin Exception:**
                - Admins can still configure permissions for locked apps
                - But locked apps won't appear on admins' dashboards either
                """)
            
            with st.expander("👥 How to create and manage groups?", expanded=False):
                st.markdown("""
                **Groups are created automatically when you assign them to users.**
                
                **To create a group:**
                1. Go to '👥 Manage Users' tab
                2. Edit an existing user or create a new one
                3. In the 'Groups' field, type group names (comma-separated)
                   - Example: `developers, analysts, team-leads`
                4. Save the user
                
                **The group will automatically appear in the permissions dropdown.**
                
                **Best Practices:**
                - Use consistent naming (e.g., lowercase, hyphens instead of spaces)
                - Group users by department or role
                - Remember: A user can be in multiple groups
                """)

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
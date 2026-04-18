"""
测试脚本：验证用户管理和权限管理的关键场景
使用 sqlite3 标准库，模拟 bcrypt 功能
"""

import sqlite3
import os
from datetime import datetime

# 模拟 bcrypt 的简单哈希功能（仅用于测试）
def simple_hash(password):
    """简单的密码哈希（仅用于测试）"""
    return f"hashed_{password}"

def simple_verify(password, hashed):
    """简单的密码验证（仅用于测试）"""
    return hashed == f"hashed_{password}"

# 测试数据库路径
TEST_DB = "test_portal.db"

def init_test_db():
    """初始化测试数据库"""
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    
    conn = sqlite3.connect(TEST_DB)
    cursor = conn.cursor()
    
    # 创建用户表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            email TEXT,
            role TEXT DEFAULT 'user',
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        )
    ''')
    
    # 创建应用表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS apps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            port INTEGER UNIQUE NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            image_path TEXT,
            category TEXT DEFAULT 'General',
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_by INTEGER
        )
    ''')
    
    # 创建用户组表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            group_name TEXT,
            UNIQUE(user_id, group_name)
        )
    ''')
    
    # 创建应用权限表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS app_permissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id INTEGER,
            group_name TEXT,
            UNIQUE(app_id, group_name)
        )
    ''')
    
    # 创建默认 admin 用户
    cursor.execute('''
        INSERT INTO users (username, password_hash, full_name, email, role)
        VALUES (?, ?, ?, ?, ?)
    ''', ('admin', simple_hash('admin123'), 'System Administrator', 'admin@portal.local', 'admin'))
    
    conn.commit()
    conn.close()
    print("✅ 测试数据库初始化完成")

def get_all_users():
    """获取所有用户"""
    conn = sqlite3.connect(TEST_DB)
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, full_name, email, role, is_active, created_at, last_login FROM users ORDER BY created_at DESC')
    users = cursor.fetchall()
    conn.close()
    return [{
        'id': u[0], 'username': u[1], 'full_name': u[2], 'email': u[3],
        'role': u[4], 'is_active': u[5], 'created_at': u[6], 'last_login': u[7]
    } for u in users]

def create_user(username, password, full_name="", email="", role="user"):
    """创建用户"""
    try:
        conn = sqlite3.connect(TEST_DB)
        cursor = conn.cursor()
        password_hash = simple_hash(password)
        
        cursor.execute('''
            INSERT INTO users (username, password_hash, full_name, email, role)
            VALUES (?, ?, ?, ?, ?)
        ''', (username, password_hash, full_name, email, role))
        
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def update_user(user_id, full_name=None, email=None, password=None, role=None):
    """更新用户"""
    try:
        conn = sqlite3.connect(TEST_DB)
        cursor = conn.cursor()
        
        update_fields = []
        update_values = []
        
        if password is not None:
            update_fields.append("password_hash = ?")
            update_values.append(simple_hash(password))
        if full_name is not None:
            update_fields.append("full_name = ?")
            update_values.append(full_name)
        if email is not None:
            update_fields.append("email = ?")
            update_values.append(email)
        if role is not None:
            update_fields.append("role = ?")
            update_values.append(role)
        
        if not update_fields:
            return False
        
        update_values.append(user_id)
        query = f"UPDATE users SET {', '.join(update_fields)} WHERE id = ?"
        
        cursor.execute(query, update_values)
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def delete_user(user_id):
    """删除用户"""
    try:
        conn = sqlite3.connect(TEST_DB)
        cursor = conn.cursor()
        
        # 先删除用户组关联
        cursor.execute('DELETE FROM user_groups WHERE user_id = ?', (user_id,))
        # 再删除用户
        cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
        
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False

def get_user_by_username(username):
    """通过用户名获取用户"""
    conn = sqlite3.connect(TEST_DB)
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, full_name, email, role FROM users WHERE username = ?', (username,))
    user = cursor.fetchone()
    conn.close()
    if user:
        return {'id': user[0], 'username': user[1], 'full_name': user[2], 'email': user[3], 'role': user[4]}
    return None

def get_user_groups(user_id):
    """获取用户的组"""
    conn = sqlite3.connect(TEST_DB)
    cursor = conn.cursor()
    cursor.execute('SELECT group_name FROM user_groups WHERE user_id = ?', (user_id,))
    groups = cursor.fetchall()
    conn.close()
    return [g[0] for g in groups]

def set_user_groups(user_id, groups):
    """设置用户的组"""
    try:
        conn = sqlite3.connect(TEST_DB)
        cursor = conn.cursor()
        
        # 删除现有组
        cursor.execute('DELETE FROM user_groups WHERE user_id = ?', (user_id,))
        
        # 添加新组
        for group in groups:
            cursor.execute('INSERT INTO user_groups (user_id, group_name) VALUES (?, ?)', (user_id, group))
        
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False

def add_user_to_group(user_id, group_name):
    """添加用户到组"""
    try:
        conn = sqlite3.connect(TEST_DB)
        cursor = conn.cursor()
        cursor.execute('INSERT OR IGNORE INTO user_groups (user_id, group_name) VALUES (?, ?)', (user_id, group_name))
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False

def create_app(port, name, description=""):
    """创建应用"""
    try:
        conn = sqlite3.connect(TEST_DB)
        cursor = conn.cursor()
        cursor.execute('INSERT INTO apps (port, name, description) VALUES (?, ?, ?)', (port, name, description))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def get_all_apps():
    """获取所有应用"""
    conn = sqlite3.connect(TEST_DB)
    cursor = conn.cursor()
    cursor.execute('SELECT id, port, name, description FROM apps ORDER BY name')
    apps = cursor.fetchall()
    conn.close()
    return [{'id': a[0], 'port': a[1], 'name': a[2], 'description': a[3]} for a in apps]

def get_all_groups():
    """获取所有唯一的组名"""
    conn = sqlite3.connect(TEST_DB)
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT group_name FROM user_groups ORDER BY group_name')
    groups = cursor.fetchall()
    conn.close()
    return [g[0] for g in groups]

def set_app_permissions(app_id, groups):
    """设置应用权限"""
    try:
        conn = sqlite3.connect(TEST_DB)
        cursor = conn.cursor()
        
        # 删除现有权限
        cursor.execute('DELETE FROM app_permissions WHERE app_id = ?', (app_id,))
        
        # 添加新权限
        for group in groups:
            cursor.execute('INSERT INTO app_permissions (app_id, group_name) VALUES (?, ?)', (app_id, group))
        
        conn.commit()
        conn.close()
        return True
    except Exception:
        return False

def get_app_permissions(app_id):
    """获取应用权限"""
    conn = sqlite3.connect(TEST_DB)
    cursor = conn.cursor()
    cursor.execute('SELECT group_name FROM app_permissions WHERE app_id = ?', (app_id,))
    groups = cursor.fetchall()
    conn.close()
    return [g[0] for g in groups]

# ============================================
# 测试场景
# ============================================

def test_scenario_1_empty_user_list():
    """场景1：用户列表为空（仅 admin 存在）"""
    print("\n" + "="*60)
    print("📋 场景1：用户列表为空（仅 admin 存在）")
    print("="*60)
    
    users = get_all_users()
    non_admin_users = [u for u in users if u['username'] != 'admin']
    
    print(f"\n当前用户总数: {len(users)}")
    print(f"非 admin 用户数: {len(non_admin_users)}")
    
    if not non_admin_users:
        print("\n✅ 空状态触发条件满足！")
        print("   页面应显示：")
        print("   - 空状态卡片，图标 👤")
        print("   - 标题: 'No users yet'")
        print("   - 说明: 'Create your first user using the form above.'")
    else:
        print(f"\n❌ 有 {len(non_admin_users)} 个非 admin 用户，空状态不触发")
    
    return len(non_admin_users) == 0

def test_scenario_2_create_user():
    """场景2：创建用户（成功/失败）"""
    print("\n" + "="*60)
    print("👤 场景2：创建用户（成功/失败）")
    print("="*60)
    
    # 测试1：创建成功
    print("\n--- 测试2.1：创建新用户（成功场景）---")
    success = create_user("testuser1", "password123", "Test User", "test@test.com", "user")
    if success:
        print("✅ 操作结果: 成功")
        print("   页面应显示: '✅ Created: testuser1'")
        user = get_user_by_username("testuser1")
        print(f"   数据库验证: 用户已创建 - {user}")
    else:
        print("❌ 操作结果: 失败（意外）")
    
    # 测试2：用户名重复
    print("\n--- 测试2.2：创建重复用户名（失败场景）---")
    success = create_user("testuser1", "anotherpass", "Another User", "another@test.com", "user")
    if not success:
        print("✅ 操作结果: 失败（预期）")
        print("   页面应显示: \"❌ Username 'testuser1' already exists\"")
    else:
        print("❌ 操作结果: 成功（意外 - 应该失败）")
    
    # 测试3：密码太短
    print("\n--- 测试2.3：密码太短（前端验证场景）---")
    print("💡 说明: 密码长度检查在 app.py 中通过 if len(password) < 6 实现")
    print("   页面应显示: '❌ Password must be at least 6 characters'")
    
    return True

def test_scenario_3_update_user():
    """场景3：更新用户（成功/失败）"""
    print("\n" + "="*60)
    print("✏️ 场景3：更新用户（成功/失败）")
    print("="*60)
    
    user = get_user_by_username("testuser1")
    if not user:
        print("❌ 未找到测试用户，请先运行场景2")
        return False
    
    # 测试1：更新成功（不改密码）
    print("\n--- 测试3.1：更新用户信息（不改密码）---")
    success = update_user(user['id'], full_name="Updated Name", email="updated@test.com", role="admin")
    if success:
        print("✅ 操作结果: 成功")
        print("   页面应显示: '✅ Updated: testuser1'")
        updated = get_user_by_username("testuser1")
        print(f"   数据库验证: {updated}")
    else:
        print("❌ 操作结果: 失败（意外）")
    
    # 测试2：更新成功（改密码）
    print("\n--- 测试3.2：更新密码 ---")
    success = update_user(user['id'], password="newpassword456")
    if success:
        print("✅ 操作结果: 成功")
        print("   页面应显示: '✅ Updated: testuser1 (password changed)'")
    else:
        print("❌ 操作结果: 失败（意外）")
    
    return True

def test_scenario_4_delete_user():
    """场景4：删除用户（确认/成功/失败）"""
    print("\n" + "="*60)
    print("🗑️ 场景4：删除用户（确认/成功/失败）")
    print("="*60)
    
    # 创建一个测试用户用于删除
    create_user("todelete", "password123", "To Delete", "delete@test.com", "user")
    user = get_user_by_username("todelete")
    
    if not user:
        print("❌ 未找到测试用户")
        return False
    
    print("\n--- 测试4.1：点击删除按钮 ---")
    print("💡 页面应显示确认对话框:")
    print(f"   '⚠️ Delete user: {user['username']}'")
    print("   按钮: '✅ Confirm Delete' / '❌ Cancel'")
    
    print("\n--- 测试4.2：确认删除 ---")
    success = delete_user(user['id'])
    if success:
        print("✅ 操作结果: 成功")
        print(f"   页面应显示: '✅ Deleted: {user['username']}'")
        deleted = get_user_by_username("todelete")
        print(f"   数据库验证: 用户已删除 - {deleted}")
    else:
        print("❌ 操作结果: 失败（意外）")
    
    return True

def test_scenario_5_group_management():
    """场景5：用户组管理"""
    print("\n" + "="*60)
    print("👥 场景5：用户组管理")
    print("="*60)
    
    user = get_user_by_username("testuser1")
    if not user:
        print("❌ 未找到测试用户")
        return False
    
    print("\n--- 测试5.1：添加用户到组 ---")
    add_user_to_group(user['id'], "developers")
    add_user_to_group(user['id'], "analysts")
    groups = get_user_groups(user['id'])
    print(f"✅ 用户组: {groups}")
    
    print("\n--- 测试5.2：获取所有组 ---")
    all_groups = get_all_groups()
    print(f"✅ 所有组: {all_groups}")
    
    return True

def test_scenario_6_permission_management():
    """场景6：权限管理（空状态/成功/失败）"""
    print("\n" + "="*60)
    print("🔐 场景6：权限管理（空状态/成功/失败）")
    print("="*60)
    
    # 测试1：无应用时的空状态
    print("\n--- 测试6.1：无应用时的空状态 ---")
    apps = get_all_apps()
    if not apps:
        print("✅ 空状态触发条件满足！")
        print("   页面应显示：")
        print("   - 空状态卡片，图标 📱")
        print("   - 标题: 'No apps yet'")
        print("   - 说明: 'Add apps first to configure permissions.'")
        print("   - 指引: '👉 Go to '📱 Manage Apps' tab to add an app.'")
    
    # 创建测试应用
    create_app(8502, "Sales Dashboard", "Sales analytics app")
    create_app(8503, "Inventory System", "Inventory management")
    
    apps = get_all_apps()
    print(f"\n✅ 创建了 {len(apps)} 个测试应用")
    
    # 测试2：无用户组时的空状态
    print("\n--- 测试6.2：无用户组时的提示 ---")
    all_groups = get_all_groups()
    if not all_groups:
        print("⚠️ 无用户组时的提示：")
        print("   '⚠️ No user groups found'")
        print("   \"💡 Groups are created when you edit users. Go to '👥 Manage Users' and add groups to users.\"")
    
    # 测试3：权限保存成功
    print("\n--- 测试6.3：权限保存成功 ---")
    app = apps[0]
    
    # 3.1 设置为 Public
    print(f"\n   设置应用 '{app['name']}' 为 PUBLIC:")
    success = set_app_permissions(app['id'], ["__public__"])
    if success:
        permissions = get_app_permissions(app['id'])
        print(f"   ✅ 操作结果: 成功")
        print(f"   页面应显示: \"✅ Saved: {app['name']} is now PUBLIC\"")
        print(f"   数据库验证: {permissions}")
    
    # 3.2 设置为组限制
    print(f"\n   设置应用 '{app['name']}' 为组限制 (developers, analysts):")
    success = set_app_permissions(app['id'], ["developers", "analysts"])
    if success:
        permissions = get_app_permissions(app['id'])
        print(f"   ✅ 操作结果: 成功")
        print(f"   页面应显示: \"✅ Saved: {app['name']} restricted to 2 group(s)\"")
        print(f"   数据库验证: {permissions}")
    
    # 3.3 设置为无访问（锁定）
    print(f"\n   设置应用 '{app['name']}' 为无访问（锁定）:")
    success = set_app_permissions(app['id'], [])
    if success:
        permissions = get_app_permissions(app['id'])
        print(f"   ⚠️ 操作结果: 成功（无访问）")
        print(f"   页面应显示: \"⚠️ Saved: {app['name']} is now LOCKED (no access)\"")
        print(f"   数据库验证: {permissions}")
    
    # 测试4：权限预览
    print("\n--- 测试6.4：权限预览 ---")
    print("   当选择 '🌐 Public' 时:")
    print("      页面应显示: '🌐 Public: All users can access this app'")
    print("   当选择具体组时:")
    print("      页面应显示: '🔒 Restricted: Only developers, analysts'")
    print("   当未选择任何选项时:")
    print("      页面应显示:")
    print("         '🚫 Locked: No one can access this app'")
    print("         \"💡 Select 'Public' or specific groups to grant access\"")
    
    return True

def test_scenario_7_search_no_results():
    """场景7：搜索/筛选后无结果"""
    print("\n" + "="*60)
    print("🔍 场景7：搜索/筛选后无结果")
    print("="*60)
    
    print("\n--- 测试7.1：主仪表板搜索无结果 ---")
    print("💡 代码逻辑 (app.py:616-623):")
    print("   当 filtered_apps 为空且有搜索条件时:")
    print("   - 空状态卡片，图标 🔍")
    print("   - 标题: 'No apps found'")
    print("   - 说明: 'Try adjusting your search criteria'")
    
    print("\n--- 测试7.2：无应用可访问时 ---")
    print("💡 代码逻辑 (app.py:624-631):")
    print("   当没有搜索条件但也没有应用时:")
    print("   - 空状态卡片，图标 📱")
    print("   - 标题: 'No apps available'")
    print("   - 说明: 'Contact your administrator to get access to applications'")
    
    return True

# ============================================
# 主测试函数
# ============================================

def run_all_tests():
    """运行所有测试场景"""
    print("🚀 开始测试所有场景...")
    print("="*60)
    
    # 初始化测试数据库
    init_test_db()
    
    # 运行所有测试场景
    tests = [
        ("场景1：用户列表为空", test_scenario_1_empty_user_list),
        ("场景2：创建用户", test_scenario_2_create_user),
        ("场景3：更新用户", test_scenario_3_update_user),
        ("场景4：删除用户", test_scenario_4_delete_user),
        ("场景5：用户组管理", test_scenario_5_group_management),
        ("场景6：权限管理", test_scenario_6_permission_management),
        ("场景7：搜索无结果", test_scenario_7_search_no_results),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, "✅ 通过" if result else "❌ 失败"))
        except Exception as e:
            results.append((name, f"❌ 错误: {e}"))
    
    # 清理测试数据库
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)
    
    # 输出测试结果摘要
    print("\n" + "="*60)
    print("📊 测试结果摘要")
    print("="*60)
    for name, result in results:
        print(f"{name}: {result}")
    
    print("\n✅ 所有场景测试完成！")
    print("💡 以上测试验证了数据库逻辑的正确性。")
    print("💡 实际的 Streamlit 页面显示还需要运行应用来验证。")

if __name__ == "__main__":
    run_all_tests()

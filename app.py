from flask import Flask, request, jsonify, render_template_string
import requests

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Scratch コメントフィルター</title>
<style>
  body { font-family: sans-serif; max-width: 700px; margin: 30px auto; padding: 0 16px; background: #f5f7fa; }
  .card { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 20px; }
  input { padding: 8px; border: 1px solid #ccc; border-radius: 6px; }
  button { padding: 8px 14px; background: #4d97ff; color: white; border: none; border-radius: 6px; cursor: pointer; }
  button.del { background: #ff4d4d; padding: 4px 8px; margin-left: 8px; font-size: 12px; }
  .comment { border-bottom: 1px solid #eee; padding: 10px 0; }
  .author { font-weight: bold; color: #4d97ff; }
</style>
</head>
<body>
  <div class="card">
    <h3>非表示ユーザー設定</h3>
    <input id="ngInput" placeholder="Scratchユーザー名">
    <button onclick="addNg()">追加</button>
    <ul id="ngList"></ul>
  </div>

  <div class="card">
    <h3>プロジェクトのコメントを見る</h3>
    <input id="projId" placeholder="プロジェクトID (例: 104)">
    <button onclick="loadComments()">取得</button>
    <div id="status" style="margin-top:10px;color:#666;"></div>
    <div id="comments" style="margin-top:15px;"></div>
  </div>

<script>
const KEY = 'sch_users';
let U = JSON.parse(localStorage.getItem(KEY) || '[]');
let lastComments = [];

function drawNg() {
  const ul = document.getElementById('ngList');
  ul.innerHTML = '';
  U.forEach((v, i) => {
    const li = document.createElement('li');
    li.textContent = v;
    const b = document.createElement('button');
    b.textContent = '削除';
    b.className = 'del';
    b.onclick = () => { U.splice(i, 1); saveNg(); };
    li.appendChild(b);
    ul.appendChild(li);
  });
}

function saveNg() {
  localStorage.setItem(KEY, JSON.stringify(U));
  drawNg();
  renderComments();
}

function addNg() {
  const inp = document.getElementById('ngInput');
  const v = inp.value.trim();
  if (v && !U.includes(v)) {
    U.push(v);
    saveNg();
    inp.value = '';
  }
}

async function loadComments() {
  const id = document.getElementById('projId').value.trim().replace(/\D/g, '');
  if (!id) return;
  document.getElementById('status').textContent = '読み込み中...';
  const res = await fetch('/api/comments/' + id);
  const data = await res.json();
  if (data.error) {
    document.getElementById('status').textContent = 'エラー: ' + data.error;
    return;
  }
  lastComments = data.comments;
  document.getElementById('status').textContent = `全 ${lastComments.length} 件取得しました`;
  renderComments();
}

function renderComments() {
  const box = document.getElementById('comments');
  box.innerHTML = '';
  const visible = lastComments.filter(c => !U.includes(c.author.username));
  visible.forEach(c => {
    const div = document.createElement('div');
    div.className = 'comment';
    div.innerHTML = `<div class="author">${c.author.username}</div><div>${c.content}</div>`;
    box.appendChild(div);
  });
}

drawNg();
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/health")
def health():
    return "OK", 200

@app.route("/api/comments/<project_id>")
def get_comments(project_id):
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        p_res = requests.get(f"https://api.scratch.mit.edu/projects/{project_id}", headers=headers, timeout=10)
        if p_res.status_code != 200:
            return jsonify({"error": f"プロジェクトが見つかりません (HTTP {p_res.status_code})"})
        author = p_res.json().get("author", {}).get("username")

        c_res = requests.get(
            f"https://api.scratch.mit.edu/users/{author}/projects/{project_id}/comments?offset=0&limit=40",
            headers=headers, timeout=10
        )
        if c_res.status_code != 200:
            return jsonify({"error": f"コメント取得に失敗しました (HTTP {c_res.status_code})"})
        return jsonify({"comments": c_res.json()})
    except Exception as e:
        return jsonify({"error": str(e)})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)

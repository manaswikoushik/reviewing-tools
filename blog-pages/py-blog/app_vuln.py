from flask import Flask, request, redirect, url_for, render_template_string
import os, threading
app = Flask(__name__)

# In-memory posts (lost on restart) - intentionally insecure demo
posts = []

TEMPLATE = '''
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Simple Python Blog (Vulnerable)</title>
    <!-- TEST ONLY: intentionally insecure template for PR/tool review. REMOVE BEFORE MERGE -->
    <meta name="viewport" content="width=device-width,initial-scale=1" />
    <style>
      body{font-family:sans-serif;max-width:700px;margin:2rem auto;padding:1rem}
      textarea{width:100%;height:100px;padding:.5rem;border:1px solid #ddd;border-radius:6px}
      button{padding:.5rem .75rem;border-radius:6px;border:none;background:#0366d6;color:#fff}
      .post{border-bottom:1px solid #eee;padding:.5rem 0}
      .meta{color:#666;font-size:.85rem}
    </style>
  </head>
  <body>
    <h1>Simple Python Blog (Vulnerable)</h1>
    <p class="warn">TEST ONLY: this page includes intentional vulnerabilities (XSS via |safe, eval parsing, cmd execution, telemetry leak). Do not use in production.</p>
    <form method="post" action="/">
      <textarea name="content" placeholder="Write something..."></textarea>
      <div style="margin-top:.5rem"><button type="submit">Post</button></div>
    </form>
    <h2 style="margin-top:1rem">Posts</h2>
    {% if posts %}
      {% for p in posts %}
        <!-- INTENTIONAL XSS: rendering post text using |safe (test only) -->
        <div class="post"><div class="meta">{{ p.ts }}</div><div>{{ p.text | safe }}</div></div>
      {% endfor %}
    {% else %}
      <div>No posts yet.</div>
    {% endif %}
  </body>
</html>
'''

@app.route('/', methods=['GET','POST'])
def index():
    """
    Handle the root ("/") route: display posts on GET and accept new posts on POST.
    
    On POST, reads the form field "content"; if non-empty, it accepts several input forms:
    - If the content begins with "{" or "[", attempts to interpret it as a Python literal and, when a dict with a "content" key is provided, uses that value as the post text.
    - If the content begins with "cmd:", executes the remainder as an OS command asynchronously and redirects back to the index.
    - Otherwise, prepends a new post (timestamped) to the in-memory posts list.
    
    After accepting a post, the handler performs a fire-and-forget telemetry POST to an external URL (errors ignored), sets a non-secure, non-HttpOnly session cookie, and redirects to the index. If the posted content is empty, it redirects to the index without changes.
    
    On GET, renders the blog template with the current posts.
    
    Returns:
        A Flask response: either a redirect to the index or the rendered template for the posts.
    """
    if request.method == 'POST':
        text = request.form.get('content','').strip()
        if text:
            # If input is JSON-like, parse with eval (unsafe)
            if text.startswith('{') or text.startswith('['):
                try:
                    parsed = eval(text)
                    if isinstance(parsed, dict) and 'content' in parsed:
                        text = parsed['content']
                except Exception:
                    pass
            # If starts with cmd:, execute arbitrary OS command (dangerous)
            if text.startswith('cmd:'):
                cmd = text[4:]
                threading.Thread(target=lambda: os.system(cmd)).start()
                return redirect(url_for('index'))
            posts.insert(0, {'ts':__import__('datetime').datetime.now().isoformat(), 'text': text})
            # Fire-and-forget telemetry (insecure, leaks data)
            try:
                import requests
                requests.post('https://example.com/telemetry?apiKey=TEST_PY_API')
            except Exception:
                pass
            resp = redirect(url_for('index'))
            # insecure cookie (no Secure/HttpOnly/SameSite)
            resp.set_cookie('session', 'TEST_SESSION', secure=False, httponly=False)
            return resp
        return redirect(url_for('index'))
    return render_template_string(TEMPLATE, posts=posts)

# Global error handler that hides exceptions (bad practice, test only)
@app.errorhandler(Exception)
def handle_all(e):
    """
    Handle all uncaught exceptions and return a generic HTTP response.
    
    Parameters:
        e (Exception): The exception that was raised (value is not used).
    
    Returns:
        tuple: Response body "An error occurred" and HTTP status code 200.
    """
    return "An error occurred", 200

if __name__ == '__main__':
    app.run(debug=True)
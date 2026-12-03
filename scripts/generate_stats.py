
import os
import json
import html
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path


USERNAME = os.environ["GITHUB_USERNAME"]
TOKEN = os.environ["GITHUB_TOKEN"]

OUTPUT = Path("profile/terminal-stats.svg")

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    followers {
      totalCount
    }
    repositories(
      first: 100
      ownerAffiliations: [OWNER]
      privacy: PUBLIC
    ) {
      totalCount
      nodes {
        stargazerCount
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      totalRepositoriesWithContributedCommits
    }
  }
}
"""


def get_github_data():
    payload = {
        "query": QUERY,
        "variables": {"login": USERNAME}
    }

    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "OlehDatsyk-Profile-Stats"
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    if result.get("errors"):
        raise RuntimeError(
            "GitHub API error: " + json.dumps(result["errors"])
        )

    user = result.get("data", {}).get("user")

    if not user:
        raise RuntimeError("GitHub user was not found.")

    return user


def format_number(value):
    return f"{value:,}"


def create_svg(data):
    contributions = data["contributionsCollection"]
    repositories = data["repositories"]

    total_stars = sum(
        repo["stargazerCount"]
        for repo in repositories["nodes"]
    )

    stats = [
        ("Repositories", repositories["totalCount"]),
        ("Stars", total_stars),
        ("Followers", data["followers"]["totalCount"]),
        ("Commits", contributions["totalCommitContributions"]),
        ("Pull Requests", contributions["totalPullRequestContributions"]),
        ("Issues", contributions["totalIssueContributions"]),
        ("Code Reviews", contributions["totalPullRequestReviewContributions"]),
        ("Contributions", contributions["contributionCalendar"]["totalContributions"]),
        ("Repositories Contributed", contributions["totalRepositoriesWithContributedCommits"]),
    ]

    updated = datetime.now(timezone.utc).strftime(
        "%d %B %Y, %H:%M UTC"
    )

    safe_username = html.escape(data["login"])

    width = 900
    height = 570

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        """
        <defs>
          <linearGradient id="background" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#111827"/>
            <stop offset="100%" stop-color="#080d16"/>
          </linearGradient>
          <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#42d392"/>
            <stop offset="100%" stop-color="#63b3ed"/>
          </linearGradient>
        </defs>

        <rect width="900" height="570" rx="18"
              fill="url(#background)"/>
        <rect x="1" y="1" width="898" height="568"
              rx="18" fill="none" stroke="#344054"/>

        <circle cx="30" cy="28" r="6" fill="#ff6b6b"/>
        <circle cx="52" cy="28" r="6" fill="#f6c85f"/>
        <circle cx="74" cy="28" r="6" fill="#42d392"/>
        """,
        f"""
        <text x="105" y="34" fill="#94a3b8"
              font-family="monospace" font-size="15">
          GITHUB TERMINAL / {safe_username}
        </text>

        <text x="38" y="91" fill="#42d392"
              font-family="monospace" font-size="25"
              font-weight="bold">
          {safe_username}@developer
        </text>

        <text x="38" y="119" fill="#94a3b8"
              font-family="monospace" font-size="14">
          GitHub Developer Statistics
        </text>

        <line x1="38" y1="145" x2="862" y2="145"
              stroke="#344054"/>
        <text x="38" y="180" fill="#f6c85f"
              font-family="monospace" font-size="17"
              font-weight="bold">
          GitHub Stats
        </text>
        """
    ]

    positions = [
        (38, 230), (330, 230), (622, 230),
        (38, 330), (330, 330), (622, 330),
        (38, 430), (330, 430), (622, 430)
    ]

    for (label, value), (x, y) in zip(stats, positions):
        safe_label = html.escape(label)

        parts.append(f"""
        <rect x="{x}" y="{y - 27}"
              width="250" height="82"
              rx="9" fill="#172334"
              stroke="#344054"/>

        <text x="{x + 16}" y="{y}"
              fill="#94a3b8"
              font-family="monospace"
              font-size="14">
          {safe_label}
        </text>

        <text x="{x + 16}" y="{y + 32}"
              fill="#e2e8f0"
              font-family="monospace"
              font-size="25"
              font-weight="bold">
          {format_number(value)}
        </text>
        """)

    parts.append(f"""
        <line x1="38" y1="500" x2="862" y2="500"
              stroke="#344054"/>

        <rect x="38" y="519" width="824" height="4"
              rx="2" fill="url(#accent)"/>

        <text x="38" y="548" fill="#42d392"
              font-family="monospace" font-size="12">
          STATUS: STATISTICS UPDATED SUCCESSFULLY
        </text>

        <text x="862" y="548" fill="#94a3b8"
              font-family="monospace" font-size="11"
              text-anchor="end">
          {html.escape(updated)}
        </text>
    </svg>
    """)

    return "\n".join(parts)


def main():
    print(f"Fetching GitHub statistics for {USERNAME}...")

    data = get_github_data()

    svg = create_svg(data)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(svg, encoding="utf-8")

    print(f"Statistics saved to {OUTPUT}")
    print("Generation completed successfully!")


if __name__ == "__main__":
    main()

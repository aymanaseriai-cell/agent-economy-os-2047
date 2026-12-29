#!/usr/bin/env python3
"""Shared sandbox launcher for AEONOMY and Aseri Systems. Plan-only by default."""
import argparse
import os
from pathlib import Path
import re
import shlex
import subprocess

SERVICES = {
    "activepieces": ("activepieces/activepieces", "8080:80", "/root/.activepieces", ["-e", "AP_DB_TYPE=PGLITE", "-e", "AP_REDIS_TYPE=MEMORY", "-e", "AP_FRONTEND_URL=http://localhost:8080"]),
    "changedetection": ("dgtlmoon/changedetection.io", "5000:5000", "/datastore", []),
    "uptime-kuma": ("louislam/uptime-kuma", "3001:3001", "/app/data", []),
}
TOOLS = list(SERVICES) + ["windmill", "github-mcp", "playwright-mcp", "lighthouse-ci", "renovate", "gitleaks"]

def image(name, value):
    if not re.fullmatch(re.escape(name) + r"@sha256:[a-f0-9]{64}", value):
        raise ValueError("Provide an independently reviewed immutable image digest for " + name)
    return value

def version(value):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", value):
        raise ValueError("Provide an independently reviewed exact package version")
    return value

def command(tool, pin, project, target):
    namespace = "aseri-" + project
    if tool in SERVICES:
        name, ports, mount, extra = SERVICES[tool]
        host, internal = ports.split(":")
        host = str(int(host) + (10000 if project == "aseri-systems" else 0))
        ports = host + ":" + internal
        extra = [v.replace("http://localhost:8080", "http://localhost:" + host) for v in extra]
        return ["docker", "run", "-d", "--name", namespace+"-"+tool, "--restart=no",
                "-p", "127.0.0.1:"+ports, "-v", namespace+"-"+tool+":"+mount, *extra, image(name,pin)]
    if tool == "github-mcp":
        return ["docker","run","--rm","-i","-e","GITHUB_PERSONAL_ACCESS_TOKEN","-e","GITHUB_READ_ONLY=1",image("ghcr.io/github/github-mcp-server",pin)]
    if tool == "playwright-mcp":
        return ["npx","--yes","@playwright/mcp@"+version(pin),"--isolated","--headless"]
    if tool == "lighthouse-ci":
        if not target.startswith(("https://","http://localhost:","http://127.0.0.1:")):
            raise ValueError("Supply an authorized website URL")
        return ["npx","--yes","--package=@lhci/cli@"+version(pin),"lhci","collect","--url="+target,"--numberOfRuns=1"]
    if tool == "gitleaks":
        return ["docker","run","--rm","--network=none","-v",str(Path(target).resolve())+":/repo:ro",image("zricethezav/gitleaks",pin),"git","/repo","--redact"]
    if tool == "renovate":
        return ["docker","run","--rm","-v",str(Path(target).resolve())+":/usr/src/app:ro","-w","/usr/src/app",image("renovate/renovate",pin),"--platform=local","--dry-run=lookup"]
    if tool == "windmill":
        folder = Path(target).resolve()
        if not (folder/"docker-compose.yml").is_file():
            raise ValueError("Supply a separately reviewed, pinned upstream Windmill compose directory")
        return ["docker","compose","--project-directory",str(folder),"-f",str(folder/"docker-compose.yml"),"-p",namespace+"-windmill","config","--quiet"]
    raise ValueError("Unknown tool")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tool",choices=TOOLS)
    p.add_argument("--project",choices=["aeonomy","aseri-systems"],required=True)
    p.add_argument("--pin",default="")
    p.add_argument("--target",default=".")
    p.add_argument("--apply",action="store_true",help="Execute on an explicitly authorized sandbox host")
    a=p.parse_args()
    try:
        cmd=command(a.tool,a.pin,a.project,a.target)
    except ValueError as e:
        p.error(str(e))
    print(shlex.join(cmd),flush=True)
    if a.apply:
        if a.tool=="github-mcp" and not os.environ.get("GITHUB_PERSONAL_ACCESS_TOKEN"):
            p.error("A scoped read-only token must already exist in the environment")
        subprocess.run(cmd,check=True)

if __name__=="__main__":
    main()

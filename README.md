# Student Registration System with a CI/CD Pipeline

A small website for keeping student records. Every time I change its code, the change is **tested, packaged, put on a live server and checked automatically**, and I get an email saying whether it worked.

**Where to start**
- **New to all this?** Read [Part 1](#part-1-the-project-in-simple-words). It needs no technical knowledge.
- **Evaluating the project?** Go to [Part 2](#part-2-technical-guide). It starts with a checklist of the assignment guidelines.
- **Want to build it yourself?** Follow [Part 3](#part-3-how-i-built-it-command-by-command). It has every step and command I used.

> **A note from me:** I built this for my CI/CD assignment. I also keep this README as my own notes for the future, so I have kept the explanations as simple as I can.

| Part 1: Simple words | Part 2: Technical guide | Part 3: Step by step |
|---|---|---|
| [What is this project?](#what-is-this-project) | [Assignment guidelines](#how-this-project-follows-the-assignment-guidelines) | [1. Fork and clone](#step-1-fork-and-clone) |
| [What problem does it solve?](#what-problem-does-it-solve) | [Pipeline stages](#pipeline-stages) | [2. Dockerfile](#step-2-add-the-dockerfile) |
| [How does it work?](#how-does-it-work) | [Why gunicorn and mongomock](#two-packages-i-added-and-why) | [3. Health, tests, database](#step-3-add-health-run-the-tests-and-connect-the-database) |
| [How is everything connected?](#how-is-everything-connected) | [Prerequisites](#prerequisites) | [4. AWS](#step-4-set-up-aws) |
| [What if something goes wrong?](#what-if-something-goes-wrong) | [Secrets](#configure-the-secrets) | [5. Pipeline and secrets](#step-5-add-the-pipeline-and-its-secrets) |
| [What is each tool for?](#what-is-each-tool-for) | [Connecting to EC2](#how-the-deploy-step-connects-to-ec2-and-why-ssh) | [6. Emails](#step-6-set-up-the-emails) |
| [Words you may not know](#words-you-may-not-know) | [Deploy manually](#deploy-manually-if-the-pipeline-is-unavailable) | [7. Test end to end](#step-7-test-it-end-to-end) |
| [Common questions](#common-questions) | [Evidence](#evidence), [Troubleshooting](#troubleshooting) | [8. Document and submit](#step-8-document-and-submit) |

## Live details

| What | Value |
|---|---|
| Application | http://13.200.144.63:5000 |
| Health check | http://13.200.144.63:5000/health |
| Pipeline runs | [GitHub Actions](https://github.com/ajitg4557/flask_practice-cicd-pipeline/actions) |
| AWS region | `ap-south-1` (Mumbai) |
| ECR repository | `flask-practice` |
| EC2 server | `flask-practice-server` (Amazon Linux 2023, `t3.micro`) |

The server runs only until the assignment is graded.

# Part 1: The project in simple words

## What is this project?

It has two halves.

**1. The website.** Think of it as a digital register for a school office. You can:

- see a list of all students
- add a student with their name, email and course
- correct a student's details
- delete a student

The records are kept in an online database, so they stay safe when the website is restarted or updated.

**2. The automatic update system.** This is the main part of the project. When I change the website's code, a series of automatic steps tests the change and puts it live. Nobody has to copy files to a server by hand. This kind of system is called a **CI/CD pipeline**.

## What problem does it solve?

Imagine a restaurant where one person cooks every dish, tastes it, packs it, delivers it and phones the customer. On a busy day, something gets skipped, and a bad dish reaches a customer.

Updating a website by hand has the same problem. Someone has to test it, package it, copy it to the server, restart it and check it, every single time. Miss one step and visitors see a broken website.

| Updating by hand | With this pipeline |
|---|---|
| Someone must remember to test | Every change is tested |
| A broken version can go live | A change that fails a test never goes live |
| Files are copied to the server by hand | The server is updated automatically |
| You find out about problems from visitors | You get an email naming the step that failed |

## How does it work?

```mermaid
flowchart TD
    A["I change the code and save it to GitHub"] --> B["The robot downloads the new code"]
    B --> C{"Do all the tests pass?"}
    C -- "No" --> X["STOP: the live website is not touched"]
    C -- "Yes" --> D["Pack the website into a sealed box"]
    D --> E["Put the box in the storeroom"]
    E --> F["The server swaps the old box for the new one"]
    F --> G{"Is the new website healthy?"}
    G -- "Yes" --> H["Email: SUCCESS, the new version is live"]
    G -- "No" --> Y["Email: FAILED at DEPLOY"]
    X --> Z["Email: FAILED at TEST"]
```

The same journey, step by step:

1. **I save a change.** I send my new code to GitHub, the online home of the project. This starts everything else.
2. **A robot picks it up.** GitHub Actions starts a fresh, temporary computer and downloads the code and the tools it needs.
3. **The robot tests the website.** It checks things like "Does the home page open?", "Can I add a student?" and "Can I delete one?". If any answer is wrong, it stops.
4. **It packs the website into a box.** The box, called a Docker image, holds the website and everything it needs to run. Its label is the unique code of my change, so we always know which version is inside.
5. **The box goes to a storeroom.** This is Amazon ECR. Every version is kept there.
6. **The server swaps the boxes.** The server, Amazon EC2, takes the new box, stops and removes the old one, and starts the new one. The site is unavailable for a few seconds during the swap.
7. **The robot does a health check.** It asks the new website, "Are you running, and can you reach your database?" Only a yes counts as success.
8. **I get an email.** It says either that the new version is live or which step failed, with a link to the details.

## How is everything connected?

This is the whole project in one picture. Solid arrows show the journey of a change. Dotted arrows show who uses what.

```mermaid
flowchart TD
    MAC["My Mac: I write the code"] -->|"1. git push"| GH["GitHub: stores the code"]
    GH -->|"2. starts"| GA["GitHub Actions: tests the code and builds the image"]
    SEC["GitHub Secrets: passwords and keys"] -.->|"unlocks access"| GA
    GA -->|"3. pushes the image"| ECR["Amazon ECR: stores the images"]
    GA -->|"4. logs in with SSH"| EC2["Amazon EC2: runs the website"]
    ECR -->|"5. server pulls the image"| EC2
    GA -->|"6. checks /health"| EC2
    GA -->|"7. sends the result"| MAIL["Gmail: success or failure email"]
    USER["Visitor's browser"] -.->|"opens port 5000"| EC2
    EC2 -.->|"reads and saves students"| DB["MongoDB Atlas: student records"]
```

**What lets each part talk to the next**

| Connection | What allows it |
|---|---|
| My Mac to GitHub | My GitHub login |
| GitHub Actions to Amazon ECR | An AWS access key that can only work with images |
| GitHub Actions to the server | The private SSH key, through port 22 |
| The server to Amazon ECR | An AWS role attached to the server, so no key is stored on it |
| The website to MongoDB Atlas | The database username and password |
| GitHub Actions to Gmail | A Gmail app password |
| A visitor to the website | Nothing. Port 5000 is open to everyone |

And this is one successful update, in the order it happens:

```mermaid
sequenceDiagram
    participant Me
    participant GitHub
    participant Robot as GitHub Actions
    participant ECR as Amazon ECR
    participant Server as EC2 server
    participant DB as MongoDB Atlas
    Me->>GitHub: git push
    GitHub->>Robot: Start the pipeline
    Robot->>Robot: Install, test, build
    Robot->>ECR: Push the new image
    Robot->>Server: Log in and deploy
    Server->>ECR: Pull the new image
    Server->>Server: Stop the old container, start the new one
    Robot->>Server: Are you healthy?
    Server->>DB: Are you there?
    DB-->>Server: Yes
    Server-->>Robot: Healthy
    Robot-->>Me: Success email
```

## What if something goes wrong?

| What happens | What the pipeline does | Effect on visitors |
|---|---|---|
| A test fails | Stops before packing anything | None. The old version keeps running |
| The box cannot be built or stored | Stops before touching the server | None. The old version keeps running |
| The new version starts but is not healthy | Marks the update as failed and shows the website's error messages | The website may be down until a fix is pushed or an older box is started |
| The server restarts | Docker starts the website again by itself | A short pause |

In the first three cases, I get an email naming the step that failed. I also broke a test on purpose to prove this works. The result is under [Evidence](#evidence).

## What is each tool for?

| Tool | Think of it as | What it does here |
|---|---|---|
| Python and Flask | The building materials | What the website is written in |
| MongoDB Atlas | The register book | Keeps the student records online |
| GitHub | The filing cabinet | Stores the code and every past version of it |
| GitHub Actions | The robot | Carries out every step |
| pytest | The inspector | Tests the website |
| Docker | The sealed box | Makes the website run the same on any computer |
| Amazon ECR | The storeroom | Keeps every packed version |
| Amazon EC2 | The shop open to the public | The computer on the internet that runs the website |
| Gmail | The messenger | Delivers the result |

## Words you may not know

| Word | Meaning |
|---|---|
| **Code** | The written instructions that make the website work |
| **Repository** | The project's folder on GitHub |
| **Push** | Sending a change from my computer to GitHub |
| **Commit SHA** | The unique code GitHub gives each change, like a receipt number |
| **CI/CD** | Continuous Integration and Continuous Deployment: test every change, then put it live automatically |
| **Pipeline** | The fixed series of steps every change goes through |
| **Image** | The packed box containing the website |
| **Container** | A box that has been opened and is running |
| **Server** | A computer that is always on and serves the website to visitors |
| **Deploy** | To put a new version on the server |
| **Health check** | Asking the website whether it is working |
| **Secret** | A password or key that is stored safely and never shown in the code |
| **SSH** | A secure way to control another computer over the internet |

## Common questions

**Are the passwords visible in this public project?**
No. Passwords and keys are kept in GitHub's locked storage, called Secrets. The pipeline can use them, but they are not in the code.

**Do the tests change real student records?**
No. The tests use a pretend database that exists only while they run.

**How do you know which version is live?**
Each box is labelled with the unique code of the change it came from. The success email shows that label.

**Can you go back to an older version?**
Yes. Older boxes stay in the storeroom, and any of them can be started again by hand.

---

# Part 2: Technical guide

To run the website on your own computer, follow [Step 3](#step-3-add-health-run-the-tests-and-connect-the-database) in Part 3.

## How this project follows the assignment guidelines

> **In simple words:** this is a checklist of what the assignment asked for, and where to find each item.

| Guideline | How it is met |
|---|---|
| Flask app with a `/health` endpoint | Route added to [`app.py`](app.py). The rest of the app's logic is unchanged |
| Tests for success and failure cases | [`test_app.py`](test_app.py), 8 tests |
| Dockerfile that runs the app on port 5000 | [`Dockerfile`](Dockerfile) |
| One pipeline tool only | GitHub Actions, [`ci-cd.yml`](.github/workflows/ci-cd.yml) |
| Runs on every push to `main` | `on: push` in the pipeline file |
| A failed test stops the pipeline | Shown in [Evidence 11](#11-the-pipeline-stops-at-the-test-stage) |
| Image tagged with the commit SHA | Build stage, not only `latest` |
| Image pushed to Amazon ECR | Push stage |
| Deployment replaces the running container | Deploy stage: pull, stop, remove, run |
| Container survives a reboot | `--restart unless-stopped` |
| Health check decides success or failure | Verify stage |
| Different emails for success and failure | Notify stage. Both include the commit SHA, branch, image tag and a link to the run. Success adds the server, failure adds the failed stage |
| No secrets in the repository | [GitHub Secrets](#configure-the-secrets), `.gitignore` and [`.env.example`](.env.example) |
| Open ports are explained | Security group table in [Prerequisites](#prerequisites) |
| Reason for choosing SSH | [How the deploy step connects to EC2](#how-the-deploy-step-connects-to-ec2-and-why-ssh) |
| Manual deployment steps | [Deploy manually](#deploy-manually-if-the-pipeline-is-unavailable) |
| Screenshots of both outcomes | [Evidence](#evidence) |

## Pipeline stages

> **In simple words:** these are the eight steps from Part 1, with the actual technology behind each one.

The pipeline uses GitHub Actions and is defined in [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml). It runs on every push to `main`.

| Stage | What it does | If it fails |
|---|---|---|
| 1. Checkout | Downloads the pushed code | Stops, failure email |
| 2. Install | `pip install -r requirements.txt` | Stops, failure email |
| 3. Test | Runs pytest | Stops, so nothing is built or deployed |
| 4. Build | Builds the image, tagged with the commit SHA | Stops, nothing is deployed |
| 5. Push | Pushes the image to Amazon ECR | Stops, nothing is deployed |
| 6. Deploy | Over SSH: pulls the image, then stops, removes and replaces the running container | Stops, failure email |
| 7. Verify | Polls `/health` on the instance up to 12 times and checks the running image has this commit's SHA | Marks the run as failed and prints the container logs |
| 8. Notify | Emails the result. A failure email names the stage that failed | |

`/health` pings MongoDB. It returns `200` when the database answers and `503` when it does not, so a container that starts and then crashes, or cannot reach its database, counts as a failed deployment.

## Two packages I added, and why

> **In simple words:** I added one tool to run the website properly on a real server, and one to keep real student records safe during testing.

The starter's `requirements.txt` has nine packages. I kept them all and added two, `gunicorn` and `mongomock`. The assignment doesn't mention either, so this section explains the choice.

```mermaid
flowchart TD
    subgraph T["While testing"]
        direction LR
        PT["pytest"] --> A1["app.py"] --> MM["mongomock: pretend database"]
    end
    subgraph L["On the live server"]
        direction LR
        V["Visitor"] --> GU["gunicorn"] --> A2["app.py"] --> AT["MongoDB Atlas: real database"]
    end
    T -->|"only if all tests pass"| L
```

### gunicorn: runs the website

- **What it is:** a program that receives visitors' requests and passes them to the Flask app. Think of the app as the cook and gunicorn as the waiters.
- **Why I used it:** the starter runs with `python app.py`, which starts Flask's own small server in debug mode. That is meant for a developer's computer. On a public server it is unsafe, because the debugger can let a stranger run code.
- **Where it is used:** the last line of the [`Dockerfile`](Dockerfile), with two workers, so one slow request doesn't block everyone.
- **What would happen without it:** the container would not start, because the Dockerfile uses it to run the app.

```dockerfile
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
```

`app:app` means "in the file `app.py`, use the object called `app`".

### mongomock: protects real data during tests

- **What it is:** a pretend MongoDB that lives in the computer's memory and disappears when the tests end. Think of it as a practice ground, where a mistake harms nobody.
- **Why I used it:** the starter's tests begin by deleting **every** student. Connected to the real database, they would erase all real records on every push.
- **Where it is used:** only in [`conftest.py`](conftest.py), which pytest reads before the tests. It swaps the real database for the pretend one. The live website never uses it.
- **What would happen without it:** the tests would need a second real database that GitHub's computers can reach, and a slow connection could fail a good change.

**Is the real database still checked?** Yes. After every deployment, `/health` contacts the real MongoDB Atlas from the live server. If it doesn't answer, the deployment is reported as failed.

## Prerequisites

> **In simple words:** these are the accounts and online resources that must exist before the pipeline can run. They are set up once, by hand. The click-by-click version is in [Step 4](#step-4-set-up-aws).

All AWS resources are in one region (`ap-south-1` is used here).

1. **MongoDB Atlas:** a free cluster, a database user, and a network access list that lets your computer and the EC2 instance connect. The database still requires the username and password.
2. **ECR:** a private repository named `flask-practice`.
3. **IAM user for the pipeline:** `flask-practice-github-pipeline`, with the `AmazonEC2ContainerRegistryPowerUser` policy and an access key. It can push images but cannot manage EC2.
4. **IAM role for EC2:** `flask-practice-ec2-role`, trusted by EC2, with the `AmazonEC2ContainerRegistryReadOnly` policy. The instance can pull images without any stored AWS keys.
5. **EC2 instance:** `flask-practice-server`, Amazon Linux 2023, x86_64, `t3.micro`, with the role above, the key pair `flask-practice-key`, an Elastic IP, and this user data to install Docker:

   ```bash
   #!/bin/bash
   dnf install -y docker
   systemctl enable --now docker
   usermod -aG docker ec2-user
   ```

6. **Security group:** `flask-practice-sg`, with these inbound rules:

   | Port | Source | Why |
   |---|---|---|
   | 22 | `0.0.0.0/0` | GitHub-hosted runners connect from changing IP addresses. Login needs the private key, as Amazon Linux disables password login. |
   | 5000 | `0.0.0.0/0` | The web app is meant to be opened by anyone, including the evaluator. |

   In a long-lived system I would close port 22 and use SSM or a self-hosted runner.
7. **Gmail:** 2-Step Verification and an [app password](https://myaccount.google.com/apppasswords).

## Configure the secrets

> **In simple words:** these are the passwords and addresses the pipeline needs, kept in GitHub's locked storage.

In GitHub, open **Settings > Secrets and variables > Actions** and add these repository secrets:

| Secret | Value |
|---|---|
| `AWS_ACCESS_KEY_ID` | Access key of the pipeline's IAM user |
| `AWS_SECRET_ACCESS_KEY` | Secret key of the same user |
| `AWS_REGION` | For example `ap-south-1` |
| `EC2_HOST` | Elastic IP of the instance |
| `EC2_USER` | `ec2-user` |
| `EC2_SSH_KEY` | Full contents of the `.pem` file, including the BEGIN and END lines |
| `MONGO_URI` | Atlas connection string, including the database name `studentDB` |
| `SECRET_KEY` | A long random string |
| `MAIL_USERNAME` | Gmail address that sends the email |
| `MAIL_PASSWORD` | Gmail app password, not the normal password |
| `MAIL_TO` | Address that receives the email |

No secret is stored in the repository. `.env` and `*.pem` are in `.gitignore`.

## How the deploy step connects to EC2, and why SSH

> **In simple words:** the robot unlocks the server with a private key, as you would unlock a door, and swaps the old version for the new one.

The runner writes the private key from GitHub Secrets to a temporary file and connects with SSH. The app's settings are sent over the same encrypted connection to a file only `ec2-user` can read, then passed to the container with `--env-file`.

I chose SSH over SSM because it needs no extra agent permissions, shows the remote output directly in the pipeline log, and uses the same commands as a manual deployment. The trade-off is that port 22 must be reachable.

The container runs with `--restart unless-stopped`, so it returns after a crash or a reboot.

## Deploy manually if the pipeline is unavailable

> **In simple words:** if the robot is ever unavailable, a person can do the same steps by typing these commands.

Run this from the project folder on a computer with Docker and the AWS CLI, replacing `<account-id>` and `<elastic-ip>`. `--platform` is needed on Apple Silicon Macs because the instance is x86_64.

```bash
export AWS_REGION=ap-south-1
export REGISTRY=<account-id>.dkr.ecr.$AWS_REGION.amazonaws.com
export IMAGE=$REGISTRY/flask-practice:$(git rev-parse HEAD)
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $REGISTRY
docker build --platform linux/amd64 -t $IMAGE .
docker push $IMAGE
echo $IMAGE
ssh -i ~/.ssh/flask-practice-key.pem ec2-user@<elastic-ip>
```

Then on the instance, using the image name printed above. `~/app.env` is left there by the pipeline. If it is missing, create it with `MONGO_URI=` and `SECRET_KEY=` lines.

```bash
export IMAGE=<image name printed above>
aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin ${IMAGE%%/*}
docker pull $IMAGE
docker stop flask-practice
docker rm flask-practice
docker run -d --name flask-practice --restart unless-stopped --env-file ~/app.env -p 5000:5000 $IMAGE
curl http://localhost:5000/health
```

To roll back, run the instance commands with an older commit's image.

## Evidence

> **In simple words:** these pictures follow the project in the order I built it. They show it working, and show it stopping safely when something is wrong.

The four pictures the assignment asks for are [the successful run](#7-all-stages-green), [the success email](#8-the-success-email), [the failed run](#11-the-pipeline-stops-at-the-test-stage) and [the failure email](#12-the-failure-email). I hid private details in some pictures.

### 1. Tests pass on my Mac

The first half shows `pip install` adding the packages the project needs. The second half shows pytest running the 8 tests, and the last line says **8 passed**.

I ran the tests on my own computer first, so that I would find mistakes before the pipeline did. They use the pretend database, so no real student record was touched.

![Tests pass on my Mac](screenshots/step3-tests-passed.png)

### 2. The website is healthy on my Mac

This is the `/health` page, opened from the Docker container running on my Mac. `healthy` means the website is working, and `connected` means the real MongoDB Atlas database answered.

The pipeline asks this same question after every deployment. Seeing it work here first proved that the Docker image and the database settings were right.

![The website is healthy on my Mac](screenshots/step3-health-check.png)

### 3. The server is running on AWS

This is `flask-practice-server` in the Mumbai region. It is a `t3.micro` in the **Running** state, with the role `flask-practice-ec2-role`, which lets it download images from ECR without a stored key.

The address shown here, `15.207.55.82`, was temporary. I took this picture just before giving the server its fixed Elastic IP, `13.200.144.63`, which is the address the website uses.

![The server is running on AWS](screenshots/step4-ec2-server.png)

### 4. The secrets are stored in GitHub

These are the 11 secrets the pipeline needs: for AWS, the server, the database, the app and the emails. GitHub shows only their names, and nobody can read the values here, not even me.

This is how the pipeline can sign in everywhere without a single password in the code.

![The secrets are stored in GitHub](screenshots/step5-github-secrets.png)

### 5. Turning on GitHub Actions

GitHub switches workflows off in a forked repository, as a safety measure. The pipeline cannot run until the owner clicks the green button.

This is easy to miss. If a push doesn't start anything in a new fork, this is the first place to look.

![Turning on GitHub Actions](screenshots/step5-enable-actions.png)

### 6. The first pipeline run succeeds

My first push to `main` started the pipeline by itself. The green tick means that every stage passed, and the whole run took about a minute.

The short code `39ff8a6` is the start of the commit SHA. The Docker image has the same code as its tag, so I can always tell which change is live.

![The first pipeline run succeeds](screenshots/step7-first-run.png)

### 7. All stages green

This is the inside of that first run. Every stage from **1. Checkout** to **8. Notify success** has a tick, including the deployment to EC2 and the `/health` check.

**8. Notify failure** is skipped, which is correct, because nothing failed. The steps without a number are small preparation and clean-up steps.

![All stages green](screenshots/01-success-run.png)

### 8. The success email

The subject starts with ✅ SUCCESS. The email gives the commit SHA, the branch, the image tag in ECR, the server that was updated and a link to the pipeline run.

It means I know the new version is live without opening GitHub or AWS.

![The success email](screenshots/02-success-email.png)

### 9. The broken run appears

I changed one test on purpose so that it would fail, and pushed it. The new run at the top has a red cross, and the earlier successful run is below it.

It stopped after 25 seconds, because the pipeline doesn't build or deploy anything once a test has failed.

![The broken run appears](screenshots/step7-broken-run-list.png)

### 10. Summary of the broken run

The summary shows **Failure**, the commit that caused it (`50782f8`) and that a push started it. `exit code 1` is how a program says that something went wrong.

This page answers the first two questions after a failure: which change caused it, and when.

![Summary of the broken run](screenshots/step7-broken-run-summary.png)

### 11. The pipeline stops at the Test stage

**3. Test** is red. Build, push, deploy and verify are all skipped, so the broken change never reached the server and the old version stayed live.

**8. Notify failure** still ran. The pipeline reports the problem even though it stopped early.

![The pipeline stops at the Test stage](screenshots/03-failed-run.png)

### 12. The failure email

The subject says ❌ FAILED at TEST, so the failed stage is clear before the email is even opened. Inside are the reason, the commit SHA, the branch and a link to the logs.

It looks different from the success email on purpose, so the two can't be confused.

![The failure email](screenshots/04-failure-email.png)

### 13. All three runs together

From bottom to top: the first run passed, the broken run failed, and the run after I undid the mistake passed again. All three were started by a push to `main`.

The third run also replaced the container that was already running. Its deploy log says `Replacing old container`.

![All three runs together](screenshots/step7-all-three-runs.png)

## Troubleshooting

> **In simple words:** common problems and where to look first.

| Problem | Likely cause |
|---|---|
| Deploy times out on SSH | Port 22 is closed in the security group, or `EC2_HOST` is wrong |
| `Permission denied (publickey)` | `EC2_SSH_KEY` is incomplete or belongs to another key pair |
| `docker: command not found` | The user data did not run. Install Docker by hand |
| ECR pull is denied on EC2 | The IAM role is not attached to the instance |
| `failed to connect to the docker API` on the Mac | Docker Desktop is not running. Open it and wait a minute |
| `/health` returns 503 | The Atlas access list does not allow the EC2 IP, or `MONGO_URI` is wrong or has no database name |
| Email login is rejected | `MAIL_PASSWORD` is not an app password |

# Part 3: How I built it, command by command

These are my notes for repeating the project later. They follow the eight steps of the assignment, in order. Each command has a line above it saying what it does.

**How to read the commands**
- Unless a step says otherwise, run them in the VS Code terminal on the Mac, inside the project folder.
- Text in capitals, such as `YOUR-ELASTIC-IP`, must be replaced with your own value.
- Many commands print nothing when they work. That is normal.

**What I needed before starting:** accounts on GitHub, AWS and MongoDB Atlas, a Gmail account with 2-Step Verification, and Git, VS Code, Docker Desktop and Python 3 on the Mac.

```mermaid
flowchart TD
    subgraph A["Build it"]
        direction LR
        S1["1. Fork and clone"] --> S2["2. Dockerfile"] --> S3["3. Health route, tests, database"] --> S4["4. AWS"]
    end
    subgraph B["Automate it and prove it"]
        direction LR
        S5["5. Pipeline and secrets"] --> S6["6. Emails"] --> S7["7. Test it end to end"] --> S8["8. Document and submit"]
    end
    A --> B
```

## Step 1: Fork and clone

**Why:** to get my own copy of the starter project, on GitHub and on my Mac.

First, in the browser: open [flask_Practice](https://github.com/mohanDevOps-arch/flask_Practice), click **Fork**, name it, keep it public, and click **Create fork**.

Go to the folder where I keep my projects:
```bash
cd ~/projects
```
Download my copy into a folder called `flask_Practice`:
```bash
git clone https://github.com/ajitg4557/flask_practice-cicd-pipeline.git flask_Practice
```
Go into the project:
```bash
cd flask_Practice
```
List the files, to check that `app.py` and `templates` are there:
```bash
ls
```

## Step 2: Add the Dockerfile

**Why:** the Dockerfile is the recipe for packing the website into a box that runs the same everywhere.

Remove the starter's old pipelines, because the assignment allows only one, and a script that had a password in it:
```bash
git rm azure-pipelines.yml start_flask.sh .github/workflows/securegate.yml .github/workflows/securegate-summary.yaml
```
Then I added these files, which are all in this repository: `Dockerfile`, `.dockerignore`, `.env.example`, `conftest.py` and `.github/workflows/ci-cd.yml`. I also updated `app.py`, `test_app.py`, `requirements.txt` and `.gitignore`.

Start Docker Desktop:
```bash
open -a Docker
```
Check that Docker is running. It should show a **Server** section with no error:
```bash
docker info
```
Build the image. The dot at the end means "use this folder":
```bash
docker build -t flask-practice:local .
```
Check that the image exists. It should show one row with the tag `local`:
```bash
docker images flask-practice
```

## Step 3: Add `/health`, run the tests and connect the database

**Why:** `/health` lets the pipeline ask, "Are you working, and can you reach your database?"

### Run the tests

See the route in the code:
```bash
grep -A 8 "/health" app.py
```
Create a private toolbox for this project's Python packages, so they don't mix with other projects:
```bash
python3 -m venv venv
```
Turn the toolbox on. The prompt then starts with `(venv)`:
```bash
source venv/bin/activate
```
Install the packages the project needs:
```bash
pip install -r requirements.txt
```
Run the 8 tests. The last line should say `8 passed`:
```bash
python -m pytest -v
```

### Connect the real database

In [MongoDB Atlas](https://cloud.mongodb.com), in the browser:
1. Create a free (M0) cluster on AWS, in Mumbai.
2. Under **Database Access**, add a user for this app. Use only letters and numbers in the password, because symbols such as `@` break the connection string.
3. Under **Network Access**, add my current IP address.
4. Click **Connect > Drivers > Python** and copy the line starting with `mongodb+srv://`.

Create my private settings file from the template. `-n` means it won't overwrite an existing one:
```bash
cp -n .env.example .env
```
Generate a random secret key, and copy what it prints:
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```
Fill in `.env` in VS Code, without quotes. `studentDB` is the database name, and MongoDB creates it when the first student is saved:
```
MONGO_URI=mongodb+srv://YOUR-USER:YOUR-PASSWORD@YOUR-CLUSTER.mongodb.net/studentDB?retryWrites=true&w=majority
SECRET_KEY=YOUR-GENERATED-KEY
```
Check that Git ignores the file. It should print `.env`:
```bash
git check-ignore .env
```
Start the website in Docker with these settings. My Mac uses port 5001 because AirPlay often takes 5000. Inside the box it is still 5000:
```bash
docker run --rm -p 5001:5000 --env-file .env flask-practice:local
```
Open [localhost:5001/health](http://localhost:5001/health). It should say `healthy` and `connected`. Then open [localhost:5001](http://localhost:5001), add a student, and find them in Atlas under **Browse Collections**. Press **Control + C** to stop.

## Step 4: Set up AWS

**Why:** the website needs a storeroom for its boxes (ECR), a server to run on (EC2), and permission for each part to do only its own job (IAM).

### In the AWS Console (browser)

Use the region **Asia Pacific (Mumbai), ap-south-1**, throughout.

| # | Create | Settings |
|---|---|---|
| 1 | **ECR** repository | Private, named `flask-practice` |
| 2 | **IAM user** `flask-practice-github-pipeline` | Policy `AmazonEC2ContainerRegistryPowerUser`. No console access. Create an access key and download the `.csv` file |
| 3 | **IAM role** `flask-practice-ec2-role` | AWS service: EC2. Policy `AmazonEC2ContainerRegistryReadOnly` |
| 4 | **EC2 instance** `flask-practice-server` | Amazon Linux 2023, 64-bit (x86), `t3.micro`, key pair `flask-practice-key` (RSA, `.pem`), public IP on |
| 5 | **Security group** `flask-practice-sg` | Inbound: SSH on port 22 and Custom TCP on port 5000, both from `0.0.0.0/0`. The reasons are in [Prerequisites](#prerequisites) |
| 6 | **Advanced details** of the instance | IAM instance profile `flask-practice-ec2-role`, and the user data script below |
| 7 | **Elastic IP** | Allocate it, then associate it with the instance, so the address never changes |

User data script. It installs Docker, starts it, and lets `ec2-user` use it. AWS runs it once, when the server is first created:
```bash
#!/bin/bash
dnf install -y docker
systemctl enable --now docker
usermod -aG docker ec2-user
```
Last, in Atlas, add the Elastic IP under **Network Access** so that the server can reach the database.

### Check the server from the Mac

Move the key to a private folder outside the project:
```bash
mkdir -p ~/.ssh && mv ~/Downloads/flask-practice-key.pem ~/.ssh/
```
Make the key readable only by me. SSH refuses to use it otherwise:
```bash
chmod 400 ~/.ssh/flask-practice-key.pem
```
Log in to the server. Type `yes` the first time it asks:
```bash
ssh -i ~/.ssh/flask-practice-key.pem ec2-user@YOUR-ELASTIC-IP
```
**On the server,** check that Docker is running. Before the first deployment, the table is empty:
```bash
docker ps
```
**On the server,** check that it is using its role. The `Arn` line should mention `flask-practice-ec2-role`:
```bash
aws sts get-caller-identity
```
Leave the server and return to the Mac:
```bash
exit
```

## Step 5: Add the pipeline and its secrets

**Why:** the pipeline runs on GitHub's computers, so it needs safe access to AWS, the server and the database.

In the browser, open the repository's **Settings > Secrets and variables > Actions > New repository secret**. Add the secrets listed in [Configure the secrets](#configure-the-secrets). These commands copy the long values without showing them, ready to paste into the **Secret** box.

Copy the server key, for `EC2_SSH_KEY`:
```bash
pbcopy < ~/.ssh/flask-practice-key.pem
```
Copy the database connection string, for `MONGO_URI`:
```bash
grep '^MONGO_URI=' .env | cut -d= -f2- | tr -d '\n' | pbcopy
```
Copy the app's secret key, for `SECRET_KEY`:
```bash
grep '^SECRET_KEY=' .env | cut -d= -f2- | tr -d '\n' | pbcopy
```
`AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` come from the `.csv` file downloaded in step 4.

## Step 6: Set up the emails

**Why:** the pipeline signs in to Gmail to send the result. Google doesn't accept the normal password for this, so it needs an app password.

1. Turn on **2-Step Verification** in the Google account.
2. Open [App passwords](https://myaccount.google.com/apppasswords) and create one. Google shows the 16 letters only once.
3. Add three more GitHub secrets: `MAIL_USERNAME` (the Gmail address that made the app password), `MAIL_PASSWORD` (the 16 letters, without spaces) and `MAIL_TO` (where the emails should arrive).

## Step 7: Test it end to end

**Why:** to prove that good code goes live and bad code is stopped.

### The first successful run

In the browser, open the repository's **Actions** tab and enable workflows. GitHub turns them off in a fork.

Get all the changes ready to save:
```bash
git add .
```
List what will be uploaded. `.env`, `venv` and the `.pem` key must **not** be in the list:
```bash
git status
```
Check that the public template holds only placeholders, with no real password:
```bash
cat .env.example
```
Save the changes in Git:
```bash
git commit -m "Add CI/CD pipeline with Docker, ECR, EC2 deploy and email alerts"
```
Upload them. This starts the pipeline:
```bash
git push origin main
```
Watch the run in the **Actions** tab, check the email, and open the website.

### The broken run, on purpose

Make one test expect the wrong name, so that it fails. `sed` is find and replace. The website's own code doesn't change:
```bash
sed -i '' 's/assert b"Test Student" in/assert b"Wrong Student" in/' test_app.py
```
Check that only one line changed:
```bash
git diff test_app.py
```
Save the broken test:
```bash
git commit test_app.py -m "Break a test on purpose to show the pipeline stops"
```
Upload it. The run should turn red at **3. Test**, and nothing should be deployed:
```bash
git push origin main
```

### Fix it again

Check that the last saved change is the broken test:
```bash
git log -1 --oneline
```
Undo it with a new change, which keeps the history of both:
```bash
git revert --no-edit HEAD
```
Upload the fix. The run should be green, and its deploy log should say `Replacing old container`:
```bash
git push origin main
```

## Step 8: Document and submit

**Why:** the evaluator needs to see the proof without running anything.

Create a folder for the screenshots shown under [Evidence](#evidence):
```bash
mkdir -p screenshots
```
Open it in Finder, to drag the images in:
```bash
open screenshots
```
Get the README and the screenshots ready:
```bash
git add README.md screenshots
```
Check the list before saving. The repository is public, so no picture may show a password, a key or a private email:
```bash
git status
```
Save them:
```bash
git commit -m "Add final README and evidence screenshots"
```
Upload them. This runs the pipeline once more:
```bash
git push origin main
```
Then submit a file with the repository link on Vlearn.

## 🚨 After grading: avoid AWS charges
> 🔴 **My experience:** in my previous AWS account, I used up the whole free tier quota in just 3 days. Setting up a new account is not easy either, because it needs a lot of validation and steps. So I always delete what I no longer need.

**Why:** a running server and its fixed address can cost money, even when nobody uses them.

In the AWS Console, in this order:
1. **EC2 > Instances:** terminate `flask-practice-server`.
2. **EC2 > Elastic IPs:** release the address. AWS charges for it even when no server is using it.
3. **ECR:** delete the `flask-practice` repository.
4. **IAM:** delete the access key of `flask-practice-github-pipeline`.

## Commands I will use again

| I want to | Command | Where |
|---|---|---|
| Run the tests | `python -m pytest -v` | Mac, with `(venv)` on |
| Put a change live | `git add .`, then `git commit -m "MESSAGE"`, then `git push origin main` | Mac |
| Undo the last change | `git revert --no-edit HEAD`, then `git push origin main` | Mac |
| Log in to the server | `ssh -i ~/.ssh/flask-practice-key.pem ec2-user@YOUR-ELASTIC-IP` | Mac |
| See what is running | `docker ps` | Server |
| Read the website's messages | `docker logs --tail 50 flask-practice` | Server |
| Check its health | `curl http://localhost:5000/health` | Server |
| Restart the website | `docker restart flask-practice` | Server |

## Credits and license

Forked from [mohanDevOps-arch/flask_Practice](https://github.com/mohanDevOps-arch/flask_Practice). MIT License.

# Student Registration System with a CI/CD Pipeline

A Flask and MongoDB app that lists, adds, updates and deletes students. Every push to `main` is tested, packaged as a Docker image, pushed to Amazon ECR, deployed to EC2, health checked, and reported by email.

Forked from [mohanDevOps-arch/flask_Practice](https://github.com/mohanDevOps-arch/flask_Practice).

## About this project

**In one line:** a student registration website that tests itself, updates itself on a live server, and emails me the result every time I change its code.

### What the app does

It is a small website for keeping student records. You can see all students in a list, add a new student with a name, email and course, edit their details, and delete them. The records are kept in an online database, so they are still there after the app is restarted or updated.

### The problem it solves

Without automation, a developer has to test every change by hand, copy the new version to the server, restart it and check that it works. This is slow, and one missed step can put a broken website in front of users.

Here, all of that happens automatically. This is called a **CI/CD pipeline**: Continuous Integration (every change is tested) and Continuous Deployment (every change that passes goes live).

### What happens when I change the code

1. I save my change to GitHub.
2. GitHub Actions notices it and downloads the new code.
3. It runs the tests. **If a test fails, everything stops here** and the live website is not touched.
4. If the tests pass, the app is packed into a Docker image, a sealed box with everything the app needs. The box is labelled with the exact version of the code inside it.
5. The box is stored in Amazon ECR.
6. The server, Amazon EC2, takes the new box, stops the old version and starts the new one.
7. The pipeline asks the app, "Are you healthy, and can you reach your database?" Only a yes counts as success.
8. I get an email. It says either that the new version is live, or which step failed, with a link to the details.

### What each tool is for

| Tool | In simple words |
|---|---|
| Python and Flask | The language and toolkit the website is written in |
| MongoDB Atlas | The online database that keeps the student records |
| pytest | Checks automatically that the website works as expected |
| GitHub | Stores the code and its full history |
| GitHub Actions | The robot that carries out every step |
| Docker | Packs the app into a box that runs the same on any computer |
| Amazon ECR | The storeroom for those boxes |
| Amazon EC2 | The computer on the internet that runs the website |
| Gmail | Delivers the success or failure email |

## How the pipeline works (technical details)

The pipeline uses GitHub Actions and is defined in [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml).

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

## Run it locally

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Put your real values in `.env`, then start the app. Port 5001 is used because macOS AirPlay often occupies port 5000.

```bash
flask run --port 5001
```

Run the tests with `python -m pytest -v`. They use an in-memory fake database (see `conftest.py`), so they never touch real data.

## Prerequisites

All AWS resources are in one region (`ap-south-1` is used here).

1. **MongoDB Atlas:** a free cluster, a database user, and the IP addresses of your computer and the EC2 instance in the network access list.
2. **ECR:** a private repository named `flask-practice`.
3. **IAM user for the pipeline:** has the `AmazonEC2ContainerRegistryPowerUser` policy and an access key. It can push images but cannot manage EC2.
4. **IAM role for EC2:** trusted by EC2, with the `AmazonEC2ContainerRegistryReadOnly` policy. The instance can pull images without any stored AWS keys.
5. **EC2 instance:** Amazon Linux 2023, x86_64, `t3.micro`, with the role above, a key pair, an Elastic IP, and this user data to install Docker:

   ```bash
   #!/bin/bash
   dnf install -y docker
   systemctl enable --now docker
   usermod -aG docker ec2-user
   ```

6. **Security group:**

   | Port | Source | Why |
   |---|---|---|
   | 22 | `0.0.0.0/0` | GitHub-hosted runners connect from changing IP addresses. Login needs the private key, as Amazon Linux disables password login. |
   | 5000 | `0.0.0.0/0` | The web app is meant to be opened by anyone, including the evaluator. |

   In a long-lived system I would close port 22 and use SSM or a self-hosted runner.
7. **Gmail:** 2-Step Verification and an [app password](https://myaccount.google.com/apppasswords).

## Configure the secrets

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

The runner writes the private key from GitHub Secrets to a temporary file and connects with SSH. The app's settings are sent over the same encrypted connection to a file only `ec2-user` can read, then passed to the container with `--env-file`.

I chose SSH over SSM because it needs no extra agent permissions, shows the remote output directly in the pipeline log, and uses the same commands as a manual deployment. The trade-off is that port 22 must be reachable.

The container runs with `--restart unless-stopped`, so it returns after a crash or a reboot.

## Deploy manually if the pipeline is unavailable

Run this from the project folder on a computer with Docker and the AWS CLI, replacing `<account-id>` and `<elastic-ip>`. `--platform` is needed on Apple Silicon Macs because the instance is x86_64.

```bash
export AWS_REGION=ap-south-1
export REGISTRY=<account-id>.dkr.ecr.$AWS_REGION.amazonaws.com
export IMAGE=$REGISTRY/flask-practice:$(git rev-parse HEAD)
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $REGISTRY
docker build --platform linux/amd64 -t $IMAGE .
docker push $IMAGE
echo $IMAGE
ssh -i <key>.pem ec2-user@<elastic-ip>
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

| What | Screenshot |
|---|---|
| Successful run, all stages green | ![Successful run](screenshots/01-success-run.png) |
| Success email | ![Success email](screenshots/02-success-email.png) |
| Broken run, stopped at Test | ![Failed run](screenshots/03-failed-run.png) |
| Failure email naming the stage | ![Failure email](screenshots/04-failure-email.png) |

## Troubleshooting

| Problem | Likely cause |
|---|---|
| Deploy times out on SSH | Port 22 is closed in the security group, or `EC2_HOST` is wrong |
| `Permission denied (publickey)` | `EC2_SSH_KEY` is incomplete or belongs to another key pair |
| `docker: command not found` | The user data did not run. Install Docker by hand |
| ECR pull is denied on EC2 | The IAM role is not attached to the instance |
| `/health` returns 503 | The EC2 IP is not in the Atlas access list, or `MONGO_URI` is wrong or has no database name |
| Email login is rejected | `MAIL_PASSWORD` is not an app password |

## License

MIT License

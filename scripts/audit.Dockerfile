FROM gcc:14@sha256:5a07fd96b737548c7e4a006560bbec0b7b9ee49903d23b25d0241def7d372567
RUN apt-get update -qq && apt-get install -y -qq cmake gdb strace libssl-dev && rm -rf /var/lib/apt/lists/*

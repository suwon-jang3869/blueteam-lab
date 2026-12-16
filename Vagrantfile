Vagrant.configure("2") do |config|
  config.vm.define "web01" do |web|
    web.vm.box = "bento/ubuntu-24.04"
    web.vm.hostname = "web01"
    web.vm.network "private_network", ip: "192.168.56.10"

    web.vm.provider "virtualbox" do |vb|
      vb.name = "blueteam-web01"
      vb.memory = 2048
      vb.cpus = 2
    end

    # base: ?? ?? ?? (nginx, python, ???)
    web.vm.provision "base", type: "shell", path: "scripts/provision-web.sh"
    # app: ? ??? VM? ???? ??? ???
    web.vm.provision "app", type: "shell", path: "scripts/deploy-app.sh"
  end
end

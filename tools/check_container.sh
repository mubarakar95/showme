# sh tools/check_container.sh IMAGE [docker run options]: starts the server's container and asks it something
set -e
image=$1; shift
id=$(docker run -d -p 127.0.0.1:8017:8000 "$@" "$image")
trap 'docker logs "$id" 2>&1 | tail -20; docker rm -f "$id" > /dev/null' EXIT
for i in $(seq 40); do curl -sf -o /dev/null http://127.0.0.1:8017/api/health && break; sleep 1; done
curl -sf http://127.0.0.1:8017/api/health | grep '"ok":true'
curl -sf -X POST -H 'content-type: application/json' -d '{"message": "my ac is not cooling"}' http://127.0.0.1:8017/api/chat | grep -o '"title":"Clean the filters[^"]*"'
curl -sf -o /dev/null http://127.0.0.1:8017/chat
test "$(docker exec "$id" id -un)" = showme
echo "the container is fine"

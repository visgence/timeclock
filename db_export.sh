MY_DIR=$(dirname "$(realpath "$0")")
FILENAME=$1
die() {
  echo 1>&2 "ERROR: $*"
  exit 1
}

source $MY_DIR/.env || die

PGPASSWORD=$DB_PASSWORD pg_dump -U $DB_USER -h $DB_HOST -Ft $DB_NAME > $1 || die
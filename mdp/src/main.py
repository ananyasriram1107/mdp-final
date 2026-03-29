import sys
import config
import configure
from detect import detect
import show
import client
import server

DATA_DIRECTORY = "data"


def print_usage() -> None:
    print("Usage:")
    print("  python main.py                # run parking detection")
    print("  python main.py detect         # run parking detection")
    print("  python main.py config spots 3,2  # set up 3 slots in row 1 and 2 slots in row 2")
    print("  python main.py show spots     # display configured parking slots")
    print("  python main.py client         # run Raspberry Pi image capture client")
    print("  python main.py server         # run the server that receives images")


if __name__ == "__main__":
    if len(sys.argv) >= 2:
        cmd = sys.argv[1].lower()
        if cmd == "config" and len(sys.argv) >= 4 and sys.argv[2].lower() == "spots":
            configure.spots(DATA_DIRECTORY, list(map(int, sys.argv[3].split(","))))
            sys.exit(0)
        elif cmd == "show" and len(sys.argv) >= 3 and sys.argv[2].lower() == "spots":
            show.spots(DATA_DIRECTORY)
            sys.exit(0)
        elif cmd == "detect":
            detect(DATA_DIRECTORY)
            sys.exit(0)
        elif cmd == "client":
            client.run_client()
            sys.exit(0)
        elif cmd == "server":
            server.run_server()
            sys.exit(0)
        else:
            print("Unknown command:\n")
            print_usage()
            sys.exit(1)

    detect(DATA_DIRECTORY)

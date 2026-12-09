import Link from "next/link";

/** E04-REQ-12: shown when no Session is live or the API says it is gone. */
export function Ended() {
  return (
    <main className="report">
      <h1>Your session ended.</h1>
      <p>For your privacy we delete statements after 30 minutes of no use, or when you close the tab. Your Keep, Cancel and Dispute choices are gone too.</p>
      <Link className="button" href="/">Start again</Link>
    </main>
  );
}

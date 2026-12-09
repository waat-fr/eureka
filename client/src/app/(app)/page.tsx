import { redirect } from "next/navigation";

/** The tool opens on the board of use cases: there is no other home to land on. */
export default function Home() {
  redirect("/usages");
}

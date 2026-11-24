// The 3D Cosmos route: #/cosmos[/<slug>][?focus=<entity or hub id>] (old #/observatory links still parse).
// Full-bleed studio (canvas + docked Study Inspector). The galaxy chosen in the camera bar and the selection are
// mirrored into the URL (history.replaceState) so every view of the sky is a shareable link. three loads only
// inside Stage's effect.
import { useCallback } from "react";
import { navigate, type Route } from "../lib/router";
import Stage from "./observatory/Stage";

export default function Observatory({ route }: { route: Extract<Route, { view: "observatory" }> }) {
  const onRoute = useCallback((slug: string | undefined, focus: string | undefined) => {
    navigate({ view: "observatory", slug, focus }, { replace: true });
  }, []);
  return (
    <div className="page full">
      <Stage variant="page" slug={route.slug} focus={route.focus} onRoute={onRoute} />
    </div>
  );
}

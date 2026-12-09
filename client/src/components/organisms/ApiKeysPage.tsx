"use client";

import { useState } from "react";

import { PageHeader } from "@/components/atoms/PageHeader";
import { MintedApiKeyPanel } from "@/components/molecules/MintedApiKeyPanel";
import { ApiKeyPanel } from "@/components/organisms/ApiKeyPanel";
import { ApiKeysTable } from "@/components/organisms/ApiKeysTable";
import { CreateApiKeyDialog } from "@/components/organisms/CreateApiKeyDialog";
import { PageLayout } from "@/components/organisms/PageLayout";
import { Button } from "@/components/ui/button";
import { useTeammates } from "@/lib/api/queries";
import { useApiKeysScreen } from "@/lib/use-api-keys";

/**
 * « Clés d'API »: which machines reach the tool and what each key opens. It is
 * through these keys that skills and automations will report their runs.
 */
export function ApiKeysPage() {
  const screen = useApiKeysScreen();
  const { teammates } = useTeammates();
  const [creating, setCreating] = useState(false);

  return (
    <PageLayout
      header={
        <PageHeader
          title="Clés d'API"
          subtitle={
            screen.isManager
              ? "Quelles machines accèdent à l'outil, et ce que chaque clé ouvre. Chaque création et chaque révocation est tracée."
              : "Quelles machines accèdent à l'outil, et ce que chaque clé ouvre. Seul un manager crée ou révoque une clé."
          }
          actions={
            screen.isManager ? (
              <Button className="cursor-pointer" onClick={() => setCreating(true)}>
                Créer une clé
              </Button>
            ) : undefined
          }
        />
      }
    >
      <div className="max-w-[1100px]">
        {screen.isLoading && <p className="text-sm text-slate-500">Chargement…</p>}

        {!screen.isLoading && screen.keys.length === 0 && (
          <p className="py-8 text-center text-sm text-slate-500">
            {screen.isManager
              ? "Aucune clé. Créez-en une pour qu'un skill ou une automatisation remonte ses exécutions."
              : "Aucune clé."}
          </p>
        )}

        {screen.keys.length > 0 && (
          <ApiKeysTable keys={screen.keys} onOpen={screen.open} />
        )}
      </div>

      <CreateApiKeyDialog
        open={creating}
        onOpenChange={setCreating}
        teammates={teammates}
        onCreate={screen.create}
      />

      {screen.opened && (
        <ApiKeyPanel
          apiKey={screen.opened}
          editable={screen.isManager}
          onRename={screen.rename}
          onChangeScopes={screen.changeScopes}
          onRevoke={screen.revoke}
          onClose={screen.close}
        />
      )}

      <MintedApiKeyPanel minted={screen.minted} onClose={screen.dismissMinted} />
    </PageLayout>
  );
}

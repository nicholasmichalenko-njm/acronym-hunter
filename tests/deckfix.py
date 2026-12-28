"""A made-up Kestrel deck for the tests that read a PowerPoint file (4.367.0, LD-2). Fictional."""
import io
import os


def picture(text="Telemtry"):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (640, 200), "white"); ImageDraw.Draw(im).text((40, 80), text, fill="black")
    b = io.BytesIO(); im.save(b, "PNG"); b.seek(0)
    return b


def make(path):
    """Slide 1 title and a bulleted list; 2 (hidden) a table and a text box in a group; 3 two lists side by side, a line break in the
    title, notes; 4 a chart and a picture; 5 the same picture and no title. Returns {name: (slide id, shape id)}."""
    from pptx import Presentation
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    from pptx.util import Inches as I
    d = Presentation(); at = {}

    def slide(layout, title=None):
        s = d.slides.add_slide(d.slide_layouts[layout])
        if title is not None:
            s.shapes.title.text = title
        return s

    def fill(tf, lines):
        tf.text = lines[0]
        for x in lines[1:]:
            tf.add_paragraph().text = x
    s = slide(1, "Kestrel ground segment overview")
    fill(s.placeholders[1].text_frame, ["The the crew tracks 7 engineers,sensors and power, thermal and data", "Site survey", "in order to launch, the client waits"])
    at["list"] = (s.slide_id, s.placeholders[1].shape_id); at["title"] = (s.slide_id, s.shapes.title.shape_id)
    s = slide(5, "Site Status"); s._element.set("show", "0")
    t = s.shapes.add_table(2, 2, I(1), I(2), I(6), I(1)); t.table.cell(0, 0).text = "Site"; t.table.cell(1, 1).text = "The bus  is ready"
    at["table"] = (s.slide_id, t.shape_id)
    g = s.shapes.add_group_shape(); b = g.shapes.add_textbox(I(1), I(4), I(4), I(1)); fill(b.text_frame, ["", "We utilize 5kg masses"])
    at["group"] = (s.slide_id, b.shape_id)
    s = slide(3, "x"); s.shapes.title.text_frame.text = "Launch\vReadiness"
    fill(s.placeholders[1].text_frame, ["Test the bus", "Track the bus."]); fill(s.placeholders[2].text_frame, ["Report", "Review"])
    s.notes_slide.notes_text_frame.text = "Say the the line twice"
    at["notes"] = (s.slide_id, s.notes_slide.notes_placeholder.shape_id if hasattr(s.notes_slide.notes_placeholder, "shape_id") else 0)
    s = slide(5, "Growth by Site")
    c = CategoryChartData(); c.categories = ["North  site", "South site"]; c.add_series("Passes", (3, 4))
    f = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(1), I(2), I(4), I(3), c); at["chart"] = (s.slide_id, f.shape_id)
    p = s.shapes.add_picture(picture(), I(5), I(2)); at["picture"] = (s.slide_id, p.shape_id)
    s = slide(6); s.shapes.add_picture(picture(), I(1), I(1)); b = s.shapes.add_textbox(I(1), I(4), I(4), I(1)); b.text_frame.text = "It was reviewed by the board of the site"
    at["last"] = (s.slide_id, b.shape_id)
    os.makedirs(os.path.dirname(path), exist_ok=True); d.save(path)
    return at

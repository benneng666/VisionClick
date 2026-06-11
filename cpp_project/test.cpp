#include <QApplication>
#include <QWidget>
#include <QPushButton>
#include <QDebug>

int main(int argc, char* argv[]) {
    QApplication app(argc, argv);
    QWidget w;
    w.setWindowTitle("Test");
    w.resize(400, 300);
    QPushButton btn("Hello Qt", &w);
    btn.move(150, 130);
    QObject::connect(&btn, &QPushButton::clicked, [](){ qDebug() << "clicked"; });
    w.show();
    return app.exec();
}
